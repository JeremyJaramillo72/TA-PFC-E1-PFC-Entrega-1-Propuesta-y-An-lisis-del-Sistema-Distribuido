"""Pruebas de servicio-ofertas contra PostgreSQL real.

Se omiten si no se define OFERTAS_TEST_DATABASE_URL. Las tablas se borran en cada prueba,
por eso el nombre de la base debe terminar en _test. RabbitMQ se reemplaza por un canal falso.
"""
import os
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import grpc
import psycopg
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from tests.ofertas_apoyo import (
    ADMIN, EMPRESA_A, EMPRESA_B, GRADUADO, Firmante, entorno, errores_contrato, errores_evento,
    oferta_valida,
)
from servicio_ofertas import base_datos
from servicio_ofertas.app import crear_app
from servicio_ofertas.config import cargar_configuracion
from servicio_ofertas.eventos import Publicador
from servicio_ofertas.grpc_servidor import bolsa_uteq_pb2, bolsa_uteq_pb2_grpc, crear_servidor
from servicio_ofertas.servicio import ServicioOfertas

URL = os.getenv("OFERTAS_TEST_DATABASE_URL")
RUTA = "/api/v1/ofertas"


@unittest.skipUnless(URL, "Definir OFERTAS_TEST_DATABASE_URL para probar con PostgreSQL")
class CasoPostgres(unittest.TestCase):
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
            OFERTAS_DB_HOST=datos["host"],
            OFERTAS_DB_PORT=str(datos.get("port", 5432)),
            OFERTAS_DB_NAME=datos["dbname"],
            OFERTAS_DB_USER=datos["user"],
            OFERTAS_DB_PASSWORD=datos["password"],
        ))

    def setUp(self):
        self.ejecutar("DROP TABLE IF EXISTS outbox_eventos, revisiones, ofertas")
        contexto = TestClient(crear_app(self.config, procesos_fondo=False))
        self.cliente = contexto.__enter__()
        self.addCleanup(contexto.__exit__, None, None, None)
        self.empresa = self.firmante.cabecera(EMPRESA_A, "EMPRESA")
        self.otra_empresa = self.firmante.cabecera(EMPRESA_B, "EMPRESA")
        self.graduado = self.firmante.cabecera(GRADUADO, "GRADUADO")
        self.admin = self.firmante.cabecera(ADMIN, "ADMIN")

    def ejecutar(self, sql, parametros=None):
        with psycopg.connect(URL) as con:
            cursor = con.execute(sql, parametros)
            return cursor.fetchall() if cursor.description else None

    def cumple(self, respuesta, status, esquema=None):
        self.assertEqual(respuesta.status_code, status, respuesta.text)
        self.assertIn("X-Correlation-ID", respuesta.headers)
        if esquema:
            self.assertEqual(errores_contrato(respuesta.json(), esquema), [])
        return respuesta.json() if respuesta.content else None

    def crear(self, cabecera=None, **cambios):
        respuesta = self.cliente.post(RUTA, json=oferta_valida(**cambios), headers=cabecera or self.empresa)
        return self.cumple(respuesta, 201, "Oferta")

    def revisar(self, oferta_id, decision="APROBADA", motivo=None):
        cuerpo = {"decision": decision} if motivo is None else {"decision": decision, "motivo": motivo}
        return self.cliente.post(f"{RUTA}/{oferta_id}/revisiones", json=cuerpo, headers=self.admin)

    def aprobada(self, **cambios):
        oferta = self.crear(**cambios)
        self.cumple(self.revisar(oferta["id"]), 201, "Revision")
        return oferta

    def ids(self, respuesta):
        return [o["id"] for o in respuesta.json()["contenido"]]

    def eventos(self):
        return self.ejecutar("SELECT tipo, cuerpo FROM outbox_eventos ORDER BY creado_en")


class TestCicloDeVida(CasoPostgres):
    def test_health(self):
        self.assertEqual(self.cliente.get("/health").json()["baseDatos"], "UP")

    def test_publicar_crea_oferta_pendiente_de_la_empresa_del_token(self):
        respuesta = self.cliente.post(RUTA, json=oferta_valida(), headers=self.empresa)
        oferta = self.cumple(respuesta, 201, "Oferta")
        self.assertEqual(respuesta.headers["Location"], f"{RUTA}/{oferta['id']}")
        self.assertEqual((oferta["estado"], oferta["origen"]), ("PENDIENTE_VALIDACION", "INTERNA"))
        self.assertEqual(oferta["empresaId"], str(EMPRESA_A))
        self.assertIsNone(oferta["fuente"])

    def test_pendiente_solo_la_ven_su_empresa_y_el_admin(self):
        oferta = self.crear()
        ruta = f"{RUTA}/{oferta['id']}"
        self.cumple(self.cliente.get(ruta, headers=self.empresa), 200, "Oferta")
        self.cumple(self.cliente.get(ruta, headers=self.admin), 200, "Oferta")
        for cabecera in (self.graduado, self.otra_empresa):
            self.cumple(self.cliente.get(ruta, headers=cabecera), 404, "ErrorResponse")
            self.assertEqual(self.ids(self.cliente.get(RUTA, headers=cabecera)), [])

    def test_aprobar_publica_la_oferta_y_registra_el_evento(self):
        oferta = self.crear()
        revision = self.cumple(self.revisar(oferta["id"]), 201, "Revision")
        self.assertEqual((revision["decision"], revision["revisadaPor"]), ("APROBADA", str(ADMIN)))
        visible = self.cumple(self.cliente.get(f"{RUTA}/{oferta['id']}", headers=self.graduado), 200, "Oferta")
        self.assertEqual(visible["estado"], "APROBADA")
        (tipo, evento), = self.eventos()
        self.assertEqual(tipo, "oferta.aprobada")
        self.assertEqual(errores_evento(evento, "oferta_aprobada.schema.json"), [])
        self.assertEqual(evento["payload"]["ofertaId"], oferta["id"])

    def test_rechazar_exige_motivo_y_no_publica_evento(self):
        oferta = self.crear()
        self.cumple(self.revisar(oferta["id"], "RECHAZADA"), 400, "ErrorResponse")
        revision = self.cumple(self.revisar(oferta["id"], "RECHAZADA", "Falta el RUC vigente."), 201, "Revision")
        self.assertEqual(revision["motivo"], "Falta el RUC vigente.")
        self.assertEqual(self.eventos(), [])
        self.cumple(self.cliente.get(f"{RUTA}/{oferta['id']}", headers=self.graduado), 404)

    def test_revisar_dos_veces_o_inexistente(self):
        oferta = self.aprobada()
        self.cumple(self.revisar(oferta["id"]), 409, "ErrorResponse")
        self.cumple(self.revisar(uuid.uuid4()), 404, "ErrorResponse")

    def test_editar_vuelve_a_pendiente(self):
        oferta = self.aprobada()
        ruta = f"{RUTA}/{oferta['id']}"
        nueva = oferta_valida(titulo="Desarrollador Backend Semi Senior", requisitos=["Python", "Docker"])
        editada = self.cumple(self.cliente.put(ruta, json=nueva, headers=self.empresa), 200, "Oferta")
        self.assertEqual((editada["estado"], editada["titulo"]), ("PENDIENTE_VALIDACION", nueva["titulo"]))
        self.assertEqual(editada["requisitos"], ["Python", "Docker"])
        self.assertGreaterEqual(editada["actualizadaEn"], oferta["actualizadaEn"])
        self.cumple(self.cliente.get(ruta, headers=self.graduado), 404)

    def test_editar_oferta_ajena(self):
        aprobada, pendiente = self.aprobada(), self.crear()
        cuerpo = oferta_valida()
        # Visible pero ajena: 403. No visible: 404, para no revelar que existe.
        self.cumple(self.cliente.put(f"{RUTA}/{aprobada['id']}", json=cuerpo, headers=self.otra_empresa), 403)
        self.cumple(self.cliente.put(f"{RUTA}/{pendiente['id']}", json=cuerpo, headers=self.otra_empresa), 404)
        self.cumple(self.cliente.put(f"{RUTA}/{uuid.uuid4()}", json=cuerpo, headers=self.empresa), 404)

    def test_cerrar_es_idempotente_y_publica_un_solo_evento(self):
        oferta = self.aprobada()
        ruta = f"{RUTA}/{oferta['id']}"
        self.assertEqual(self.cliente.delete(ruta, headers=self.empresa).status_code, 204)
        self.assertEqual(self.cliente.delete(ruta, headers=self.empresa).status_code, 204)
        cerrados = [e for t, e in self.eventos() if t == "oferta.cerrada"]
        self.assertEqual(len(cerrados), 1)
        self.assertEqual(errores_evento(cerrados[0], "oferta_cerrada.schema.json"), [])
        self.assertEqual((cerrados[0]["payload"]["rolActor"], cerrados[0]["payload"]["motivo"]),
                         ("EMPRESA", "CIERRE_MANUAL"))
        self.cumple(self.cliente.put(ruta, json=oferta_valida(), headers=self.empresa), 409, "ErrorResponse")
        self.cumple(self.cliente.get(ruta, headers=self.graduado), 404)

    def test_admin_puede_cerrar_cualquier_oferta_y_otra_empresa_no(self):
        oferta = self.aprobada()
        ruta = f"{RUTA}/{oferta['id']}"
        self.cumple(self.cliente.delete(ruta, headers=self.otra_empresa), 403, "ErrorResponse")
        self.assertEqual(self.cliente.delete(ruta, headers=self.admin).status_code, 204)
        (_, evento), = [e for e in self.eventos() if e[0] == "oferta.cerrada"]
        self.assertEqual(evento["payload"]["motivo"], "BAJA_ADMINISTRATIVA")
        self.cumple(self.cliente.delete(f"{RUTA}/{uuid.uuid4()}", headers=self.admin), 404)

    def test_revisiones_simultaneas_solo_una_gana(self):
        oferta = self.crear()
        with ThreadPoolExecutor(4) as hilos:
            codigos = list(hilos.map(lambda _: self.revisar(oferta["id"]).status_code, range(4)))
        self.assertEqual(sorted(codigos), [201, 409, 409, 409])
        self.assertEqual(len(self.eventos()), 1)


class TestBusqueda(CasoPostgres):
    def test_paginacion(self):
        for i in range(5):
            self.aprobada(titulo=f"Analista de datos {i}")
        respuesta = self.cliente.get(f"{RUTA}?page=2&size=2", headers=self.graduado)
        pagina = self.cumple(respuesta, 200, "PaginaOfertas")["pagina"]
        self.assertEqual(pagina, {"page": 2, "size": 2, "totalElementos": 5, "totalPaginas": 3})
        self.assertEqual(len(self.ids(respuesta)), 2)
        fuera = self.cumple(self.cliente.get(f"{RUTA}?page=9&size=2", headers=self.graduado), 200, "PaginaOfertas")
        self.assertEqual((fuera["contenido"], fuera["pagina"]["totalElementos"]), ([], 5))

    def test_filtros(self):
        python = self.aprobada(titulo="Desarrollador Python", modalidad="REMOTO", ubicacion="Quevedo")
        self.aprobada(titulo="Contador General", descripcion="Contabilidad y tributación.",
                      carrera="Contabilidad y Auditoría", modalidad="PRESENCIAL", ubicacion="Guayaquil")
        casos = {"texto=python": [python["id"]], "modalidad=REMOTO": [python["id"]],
                 "ubicacion=queve": [python["id"]], "carrera=software": [python["id"]],
                 "texto=%25": [], "origen=EXTERNA": []}
        for consulta, esperado in casos.items():
            with self.subTest(consulta=consulta):
                respuesta = self.cliente.get(f"{RUTA}?{consulta}", headers=self.graduado)
                self.assertEqual(self.ids(respuesta), esperado)

    def test_visibilidad_del_listado_por_rol(self):
        aprobada = self.aprobada()
        propia_pendiente = self.crear()
        ajena_pendiente = self.crear(self.otra_empresa)
        self.ejecutar("UPDATE ofertas SET fecha_cierre = %s WHERE id = %s",
                      (date.today() - timedelta(days=1), aprobada["id"]))
        vigente = self.aprobada()

        def ids(cabecera, consulta=""):
            return set(self.ids(self.cliente.get(RUTA + consulta, headers=cabecera)))

        self.assertEqual(ids(self.graduado), {vigente["id"]})
        self.assertEqual(ids(self.graduado, "?estado=PENDIENTE_VALIDACION"), set())
        self.assertEqual(ids(self.empresa), {vigente["id"], propia_pendiente["id"], aprobada["id"]})
        self.assertEqual(ids(self.admin, "?estado=PENDIENTE_VALIDACION"),
                         {propia_pendiente["id"], ajena_pendiente["id"]})


class TestVerificarVacanteGrpc(CasoPostgres):
    def consultar(self, oferta_id):
        servicio = ServicioOfertas(base_datos.crear_pool(self.config))
        servicio.pool.open(wait=True)
        self.addCleanup(servicio.pool.close)
        servidor, puerto = crear_servidor(servicio, 0, host="127.0.0.1")
        servidor.start()
        self.addCleanup(servidor.stop, None)
        with grpc.insecure_channel(f"127.0.0.1:{puerto}") as canal:
            stub = bolsa_uteq_pb2_grpc.OfertaServiceStub(canal)
            return stub.VerificarVacante(bolsa_uteq_pb2.ConsultaVacanteRequest(oferta_id=str(oferta_id)), timeout=3)

    def test_disponible_solo_si_esta_aprobada_y_vigente(self):
        pendiente, aprobada = self.crear(), self.aprobada()
        respuesta = self.consultar(aprobada["id"])
        self.assertTrue(respuesta.disponible)
        self.assertEqual((respuesta.estado, respuesta.titulo), (bolsa_uteq_pb2.APROBADA, aprobada["titulo"]))
        self.assertEqual(respuesta.fecha_cierre, aprobada["fechaCierre"])
        self.assertFalse(self.consultar(pendiente["id"]).disponible)
        self.assertEqual(self.consultar(uuid.uuid4()).estado, bolsa_uteq_pb2.ESTADO_OFERTA_NO_ESPECIFICADO)

    def test_cerrada_o_vencida_no_disponible(self):
        cerrada, vencida = self.aprobada(), self.aprobada()
        self.cliente.delete(f"{RUTA}/{cerrada['id']}", headers=self.empresa)
        self.ejecutar("UPDATE ofertas SET fecha_cierre = %s WHERE id = %s",
                      (date.today() - timedelta(days=2), vencida["id"]))
        self.assertEqual(self.consultar(cerrada["id"]).estado, bolsa_uteq_pb2.CERRADA)
        self.assertFalse(self.consultar(cerrada["id"]).disponible)
        self.assertIn("fecha de cierre", self.consultar(vencida["id"]).motivo)


class CanalFalso:
    """Imita el canal de pika con publisher confirms."""

    def __init__(self, fallar_en=None):
        self.publicados, self.fallar_en, self.is_closed = [], fallar_en, False

    def confirm_delivery(self):
        pass

    def exchange_declare(self, **opciones):
        self.exchange = opciones

    def basic_publish(self, exchange, routing_key, body, properties):
        if len(self.publicados) == self.fallar_en:
            raise OSError("RabbitMQ no responde")
        self.publicados.append((exchange, routing_key, properties.message_id))


class ConexionFalsa:
    def __init__(self, canal):
        self.canal, self.is_open = canal, True

    def channel(self):
        return self.canal

    def close(self):
        self.is_open = False


class TestPublicadorOutbox(CasoPostgres):
    def publicador(self, canal):
        pool = base_datos.crear_pool(self.config)
        pool.open(wait=True)
        self.addCleanup(pool.close)
        return Publicador(self.config, pool, lambda: ConexionFalsa(canal))

    def test_publica_y_marca_los_eventos(self):
        for _ in range(2):
            self.cliente.delete(f"{RUTA}/{self.aprobada()['id']}", headers=self.empresa)
        canal = CanalFalso()
        self.assertEqual(self.publicador(canal).publicar_pendientes(), 4)
        self.assertEqual([p[1] for p in canal.publicados],
                         ["oferta.aprobada", "oferta.cerrada", "oferta.aprobada", "oferta.cerrada"])
        self.assertEqual(canal.exchange, {"exchange": "bolsa.eventos", "exchange_type": "topic", "durable": True})
        self.assertEqual(self.ejecutar("SELECT count(*) FROM outbox_eventos WHERE publicado_en IS NULL"), [(0,)])
        self.assertEqual(self.publicador(CanalFalso()).publicar_pendientes(), 0)

    def test_si_rabbitmq_falla_el_evento_queda_pendiente(self):
        self.aprobada()
        self.aprobada()
        with self.assertRaises(OSError):
            self.publicador(CanalFalso(fallar_en=1)).publicar_pendientes()
        filas = self.ejecutar("SELECT publicado_en IS NOT NULL, intentos FROM outbox_eventos ORDER BY creado_en")
        self.assertEqual(filas, [(True, 0), (False, 1)])
        self.assertEqual(self.publicador(CanalFalso()).publicar_pendientes(), 1)


if __name__ == "__main__":
    unittest.main()
