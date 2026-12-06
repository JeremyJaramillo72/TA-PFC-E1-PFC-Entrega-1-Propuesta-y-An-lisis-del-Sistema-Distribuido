"""Pruebas de servicio-postulaciones contra PostgreSQL real.

Se omiten si no se define POSTULACIONES_TEST_DATABASE_URL. Las tablas se borran en cada prueba,
por eso el nombre de la base debe terminar en _test. PerfilService y OfertaService se reemplazan
por un doble en memoria y los eventos se revisan directamente en la outbox.
"""
import os
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from tests.ofertas_apoyo import ADMIN, EMPRESA_A, EMPRESA_B, GRADUADO, Firmante, errores_contrato, errores_evento
from tests.test_postulaciones_unitarias import OFERTA, entorno
from servicio_postulaciones import base_datos
from servicio_postulaciones.app import crear_app
from servicio_postulaciones.clientes_grpc import DependenciaCaida
from servicio_postulaciones.config import cargar_configuracion
from servicio_postulaciones.servicio import ServicioPostulaciones

URL = os.getenv("POSTULACIONES_TEST_DATABASE_URL")
RUTA = "/api/v1/postulaciones"
OTRO_GRADUADO = uuid.UUID("5d6e7f80-9a1b-4c2d-8e3f-4a5b6c7d8e02")


class ClientesFalsos:
    def __init__(self):
        self.elegible = True
        self.vacantes = {OFERTA: (True, EMPRESA_A)}
        self.caido = None
        self.llamadas = 0

    def verificar_elegibilidad(self, graduado_id, oferta_id, correlation_id):
        self.llamadas += 1
        if self.caido:
            raise DependenciaCaida(self.caido, "UNAVAILABLE")
        return {"elegible": self.elegible, "nombre": "Graduado Demo", "carrera": "Ingeniería en Software",
                "motivo": "Graduado habilitado." if self.elegible else "El graduado no tiene perfil."}

    def verificar_vacante(self, oferta_id, correlation_id):
        if oferta_id not in self.vacantes:
            return {"existe": False, "disponible": False, "empresa_id": "", "titulo": "", "motivo": "La oferta no existe."}
        disponible, empresa = self.vacantes[oferta_id]
        return {"existe": True, "disponible": disponible, "empresa_id": str(empresa), "titulo": "Oferta",
                "motivo": "" if disponible else "La oferta está CERRADA."}


@unittest.skipUnless(URL, "Definir POSTULACIONES_TEST_DATABASE_URL para probar con PostgreSQL")
class TestPostulacionesPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        datos = conninfo_to_dict(URL)
        if not datos["dbname"].endswith("_test"):
            raise RuntimeError("El nombre de la base de pruebas debe terminar en _test")
        carpeta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(carpeta.cleanup)
        cls.firmante = Firmante(carpeta.name)
        cls.config = cargar_configuracion(entorno(
            cls.firmante.ruta_publica,
            POSTULACIONES_DB_HOST=datos["host"],
            POSTULACIONES_DB_PORT=str(datos.get("port", 5432)),
            POSTULACIONES_DB_NAME=datos["dbname"],
            POSTULACIONES_DB_USER=datos["user"],
            POSTULACIONES_DB_PASSWORD=datos["password"],
        ))

    def setUp(self):
        self.ejecutar("DROP TABLE IF EXISTS claves_idempotencia, historial_estados, postulaciones, "
                      "outbox_eventos, eventos_procesados")
        self.clientes = ClientesFalsos()
        contexto = TestClient(crear_app(self.config, procesos_fondo=False, clientes=self.clientes))
        self.cliente = contexto.__enter__()
        self.addCleanup(contexto.__exit__, None, None, None)

    def ejecutar(self, sql, parametros=None):
        with psycopg.connect(URL) as con:
            cursor = con.execute(sql, parametros)
            return cursor.fetchall() if cursor.description else None

    def postular(self, oferta=OFERTA, clave=None, graduado=GRADUADO):
        cabecera = {**self.firmante.cabecera(graduado, "GRADUADO"), "Idempotency-Key": str(clave or uuid.uuid4())}
        return self.cliente.post(RUTA, json={"ofertaId": str(oferta)}, headers=cabecera)

    def cambiar(self, postulacion_id, estado, empresa=EMPRESA_A):
        return self.cliente.put(f"{RUTA}/{postulacion_id}/estado", json={"estado": estado},
                                headers=self.firmante.cabecera(empresa, "EMPRESA"))

    def eventos(self, tipo):
        return [c for (c,) in self.ejecutar(
            "SELECT cuerpo FROM outbox_eventos WHERE tipo = %s ORDER BY creado_en", (tipo,))]

    def test_postulacion_creada_con_evento_en_outbox(self):
        respuesta = self.postular()
        self.assertEqual(respuesta.status_code, 201)
        cuerpo = respuesta.json()
        self.assertEqual(errores_contrato(cuerpo, "Postulacion"), [])
        self.assertEqual(respuesta.headers["Location"], f"{RUTA}/{cuerpo['id']}")
        self.assertEqual((cuerpo["estado"], len(cuerpo["historial"])), ("ENVIADA", 1))
        (evento,) = self.eventos("postulacion.registrada")
        self.assertEqual(errores_evento(evento, "postulacion_registrada.schema.json"), [])
        self.assertEqual(evento["payload"]["empresaId"], str(EMPRESA_A))
        self.assertEqual(evento["correlationId"], respuesta.headers["X-Correlation-ID"])

    def test_idempotencia(self):
        clave = uuid.uuid4()
        primera = self.postular(clave=clave)
        llamadas = self.clientes.llamadas
        repetida = self.postular(clave=clave)
        self.assertEqual(repetida.status_code, 200)
        self.assertEqual(repetida.json(), primera.json())
        # El reintento no vuelve a consultar gRPC ni publica otro evento.
        self.assertEqual(self.clientes.llamadas, llamadas)
        self.assertEqual(len(self.eventos("postulacion.registrada")), 1)
        otra_oferta = uuid.uuid4()
        self.clientes.vacantes[otra_oferta] = (True, EMPRESA_A)
        self.assertEqual(self.postular(otra_oferta, clave=clave).status_code, 409)
        self.assertEqual(self.postular().status_code, 409)

    def test_postulaciones_simultaneas_con_la_misma_clave(self):
        clave = uuid.uuid4()
        with ThreadPoolExecutor(4) as hilos:
            codigos = sorted(hilos.map(lambda _: self.postular(clave=clave).status_code, range(4)))
        self.assertEqual(codigos, [200, 200, 200, 201])
        self.assertEqual(self.ejecutar("SELECT count(*) FROM postulaciones"), [(1,)])

    def test_validaciones_remotas(self):
        self.clientes.elegible = False
        no_elegible = self.postular()
        self.assertEqual(no_elegible.status_code, 403)
        self.assertEqual(no_elegible.json()["detalles"][0]["mensaje"], "El graduado no tiene perfil.")
        self.clientes.elegible = True
        self.assertEqual(self.postular(uuid.uuid4()).status_code, 404)
        cerrada = uuid.uuid4()
        self.clientes.vacantes[cerrada] = (False, EMPRESA_A)
        self.assertEqual(self.postular(cerrada).status_code, 409)
        self.clientes.caido = "servicio-perfiles"
        caido = self.postular()
        self.assertEqual(caido.status_code, 503)
        self.assertEqual(caido.headers["Retry-After"], "30")
        self.assertEqual(self.ejecutar("SELECT count(*) FROM postulaciones"), [(0,)])

    def test_visibilidad_por_rol(self):
        mia = self.postular().json()
        self.clientes.vacantes[OFERTA] = (True, EMPRESA_A)
        otra_oferta = uuid.uuid4()
        self.clientes.vacantes[otra_oferta] = (True, EMPRESA_B)
        ajena = self.postular(otra_oferta, graduado=OTRO_GRADUADO).json()

        def ids(usuario, rol, consulta=""):
            pagina = self.cliente.get(RUTA + consulta, headers=self.firmante.cabecera(usuario, rol)).json()
            self.assertEqual(errores_contrato(pagina, "PaginaPostulaciones"), [])
            return {p["id"] for p in pagina["contenido"]}

        self.assertEqual(ids(GRADUADO, "GRADUADO"), {mia["id"]})
        self.assertEqual(ids(EMPRESA_B, "EMPRESA"), {ajena["id"]})
        self.assertEqual(ids(ADMIN, "ADMIN"), {mia["id"], ajena["id"]})
        self.assertEqual(ids(ADMIN, "ADMIN", f"?ofertaId={OFERTA}&estado=ENVIADA"), {mia["id"]})
        detalle = f"{RUTA}/{ajena['id']}"
        self.assertEqual(self.cliente.get(detalle, headers=self.firmante.cabecera(GRADUADO, "GRADUADO")).status_code, 403)
        self.assertEqual(self.cliente.get(detalle, headers=self.firmante.cabecera(EMPRESA_B, "EMPRESA")).status_code, 200)
        self.assertEqual(self.cliente.get(f"{RUTA}/{uuid.uuid4()}", headers=self.firmante.cabecera(ADMIN, "ADMIN")).status_code, 404)

    def test_cambio_de_estado(self):
        postulacion = self.postular().json()["id"]
        self.assertEqual(self.cambiar(postulacion, "SELECCIONADA").status_code, 409)
        self.assertEqual(self.cambiar(postulacion, "EN_REVISION", EMPRESA_B).status_code, 403)
        revision = self.cambiar(postulacion, "EN_REVISION")
        self.assertEqual(revision.status_code, 200)
        self.assertEqual([h["estado"] for h in revision.json()["historial"]], ["ENVIADA", "EN_REVISION"])
        self.assertEqual(self.cambiar(postulacion, "SELECCIONADA").json()["estado"], "SELECCIONADA")
        self.assertEqual(self.cambiar(postulacion, "CERRADA").status_code, 409)
        cambios = self.eventos("postulacion.estado_cambiado")
        self.assertEqual([c["payload"]["estadoNuevo"] for c in cambios], ["EN_REVISION", "SELECCIONADA"])
        for evento in cambios:
            self.assertEqual(errores_evento(evento, "postulacion_estado_cambiado.schema.json"), [])
            self.assertEqual(evento["payload"]["origenCambio"], "EMPRESA")

    def test_saga_oferta_cerrada(self):
        enviada = self.postular().json()["id"]
        en_revision = self.postular(graduado=OTRO_GRADUADO).json()["id"]
        self.cambiar(en_revision, "EN_REVISION")
        tercero = uuid.uuid4()
        seleccionada = self.postular(graduado=tercero).json()["id"]
        self.cambiar(seleccionada, "EN_REVISION")
        self.cambiar(seleccionada, "SELECCIONADA")

        evento = {
            "eventId": str(uuid.uuid4()), "eventType": "oferta.cerrada", "correlationId": str(uuid.uuid4()),
            "payload": {"ofertaId": str(OFERTA), "cerradaPor": str(EMPRESA_A)},
        }
        pool = base_datos.crear_pool(self.config)
        pool.open(wait=True)
        self.addCleanup(pool.close)
        servicio = ServicioPostulaciones(pool, self.clientes)
        self.assertTrue(servicio.cerrar_por_oferta(evento))
        self.assertFalse(servicio.cerrar_por_oferta(evento))

        estados = dict(self.ejecutar("SELECT id::text, estado FROM postulaciones"))
        self.assertEqual(estados, {enviada: "CERRADA", en_revision: "CERRADA", seleccionada: "SELECCIONADA"})
        saga = [e for e in self.eventos("postulacion.estado_cambiado")
                if e["payload"]["origenCambio"] == "SAGA_OFERTA_CERRADA"]
        self.assertEqual(len(saga), 2)
        for e in saga:
            self.assertEqual(errores_evento(e, "postulacion_estado_cambiado.schema.json"), [])
            self.assertEqual(e["correlationId"], evento["correlationId"])


if __name__ == "__main__":
    unittest.main()
