"""Pruebas de servicio-perfiles contra PostgreSQL real.

Se omiten si no se define PERFILES_TEST_DATABASE_URL. Las tablas se borran en cada prueba,
por eso el nombre de la base debe terminar en _test. RabbitMQ no se usa: los eventos se
entregan directamente al caso de uso.
"""
import os
import tempfile
import unittest
import uuid

import psycopg
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from tests.ofertas_apoyo import ADMIN, EMPRESA_A, EMPRESA_B, GRADUADO, Firmante, errores_contrato
from tests.test_perfiles_unitarias import entorno
from servicio_perfiles import base_datos
from servicio_perfiles.app import crear_app
from servicio_perfiles.config import cargar_configuracion
from servicio_perfiles.servicio import ServicioPerfiles

URL = os.getenv("PERFILES_TEST_DATABASE_URL")
RUTA = "/api/v1/perfiles"
CORREO = "graduado.demo@uteq.edu.ec"
PDF = b"%PDF-1.4\n% hoja de vida ficticia de prueba\n%%EOF\n"


@unittest.skipUnless(URL, "Definir PERFILES_TEST_DATABASE_URL para probar con PostgreSQL")
class TestPerfilesPostgres(unittest.TestCase):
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
            PERFILES_DB_HOST=datos["host"],
            PERFILES_DB_PORT=str(datos.get("port", 5432)),
            PERFILES_DB_NAME=datos["dbname"],
            PERFILES_DB_USER=datos["user"],
            PERFILES_DB_PASSWORD=datos["password"],
        ))

    def setUp(self):
        with psycopg.connect(URL) as con:
            con.execute("DROP TABLE IF EXISTS perfiles, padron, favoritos, accesos_empresa, eventos_procesados")
        contexto = TestClient(crear_app(self.config, procesos_fondo=False))
        self.cliente = contexto.__enter__()
        self.addCleanup(contexto.__exit__, None, None, None)
        self.pool = base_datos.crear_pool(self.config)
        self.pool.open(wait=True)
        self.addCleanup(self.pool.close)
        self.servicio = ServicioPerfiles(self.pool)

    def graduado(self, usuario=GRADUADO, correo=CORREO):
        token = self.firmante.token(usuario, "GRADUADO", email=correo)
        return {"Authorization": f"Bearer {token}"}

    def crear_perfil(self, **cambios):
        cuerpo = {"habilidades": ["Python", "PostgreSQL", "python"], "disponible": True}
        cuerpo.update(cambios)
        return self.cliente.put(RUTA + "/me", json=cuerpo, headers=self.graduado())

    def subir_cv(self, contenido=PDF, cabecera=None):
        return self.cliente.put(RUTA + "/me/cv", content=contenido,
                                headers={**(cabecera or self.graduado()), "Content-Type": "application/pdf"})

    def evento_postulacion(self, empresa=EMPRESA_A, event_id=None):
        return {
            "eventId": event_id or str(uuid.uuid4()),
            "eventType": "postulacion.registrada",
            "payload": {"empresaId": str(empresa), "graduadoId": str(GRADUADO)},
        }

    def test_perfil_se_crea_desde_el_padron(self):
        self.assertEqual(self.cliente.get(RUTA + "/me", headers=self.graduado()).status_code, 404)
        respuesta = self.crear_perfil()
        self.assertEqual(respuesta.status_code, 200)
        perfil = respuesta.json()
        self.assertEqual(errores_contrato(perfil, "Perfil"), [])
        self.assertEqual((perfil["nombreCompleto"], perfil["carrera"]), ("Graduado Demo", "Ingeniería en Software"))
        # Repetidos sin importar mayúsculas se guardan una sola vez.
        self.assertEqual(perfil["habilidades"], ["Python", "PostgreSQL"])
        self.assertFalse(perfil["tieneCv"])
        self.assertEqual(self.cliente.get(RUTA + "/me", headers=self.graduado()).json(), perfil)

    def test_correo_fuera_del_padron_403(self):
        cabecera = self.graduado(uuid.uuid4(), "otra.persona@ejemplo.com")
        respuesta = self.cliente.put(RUTA + "/me", json={"habilidades": [], "disponible": True}, headers=cabecera)
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(respuesta.json()["detalles"][0]["campo"], "correo")
        self.assertEqual(self.subir_cv(cabecera=cabecera).status_code, 403)

    def test_cv_propio(self):
        self.assertEqual(self.subir_cv(b"no es pdf").status_code, 400)
        self.assertEqual(self.subir_cv().status_code, 204)
        self.assertTrue(self.cliente.get(RUTA + "/me", headers=self.graduado()).json()["tieneCv"])
        descarga = self.cliente.get(f"{RUTA}/{GRADUADO}/cv", headers=self.graduado())
        self.assertEqual(descarga.status_code, 200)
        self.assertEqual(descarga.content, PDF)
        self.assertEqual(descarga.headers["Content-Type"], "application/pdf")
        ajeno = self.cliente.get(f"{RUTA}/{uuid.uuid4()}/cv", headers=self.graduado())
        self.assertEqual(ajeno.status_code, 403)

    def test_empresa_solo_ve_a_sus_postulantes(self):
        self.crear_perfil()
        self.subir_cv()
        empresa = self.firmante.cabecera(EMPRESA_A, "EMPRESA")
        self.assertEqual(self.cliente.get(f"{RUTA}/{GRADUADO}", headers=empresa).status_code, 403)
        self.assertEqual(self.cliente.get(f"{RUTA}/{GRADUADO}/cv", headers=empresa).status_code, 403)

        evento = self.evento_postulacion()
        self.assertTrue(self.servicio.registrar_postulacion(evento))
        # La segunda entrega del mismo evento no vuelve a aplicarse.
        self.assertFalse(self.servicio.registrar_postulacion(evento))

        perfil = self.cliente.get(f"{RUTA}/{GRADUADO}", headers=empresa)
        self.assertEqual(perfil.status_code, 200)
        self.assertEqual(errores_contrato(perfil.json(), "Perfil"), [])
        self.assertEqual(self.cliente.get(f"{RUTA}/{GRADUADO}/cv", headers=empresa).content, PDF)
        otra = self.firmante.cabecera(EMPRESA_B, "EMPRESA")
        self.assertEqual(self.cliente.get(f"{RUTA}/{GRADUADO}", headers=otra).status_code, 403)
        admin = self.firmante.cabecera(ADMIN, "ADMIN")
        self.assertEqual(self.cliente.get(f"{RUTA}/{GRADUADO}", headers=admin).status_code, 200)
        self.assertEqual(self.cliente.get(f"{RUTA}/{uuid.uuid4()}", headers=admin).status_code, 404)

    def test_favoritos(self):
        ofertas = [uuid.uuid4() for _ in range(3)]
        for oferta in ofertas + ofertas[:1]:
            respuesta = self.cliente.put(f"{RUTA}/me/favoritos/{oferta}", headers=self.graduado())
            self.assertEqual(respuesta.status_code, 204)
        pagina = self.cliente.get(RUTA + "/me/favoritos?page=1&size=2", headers=self.graduado()).json()
        self.assertEqual(errores_contrato(pagina, "PaginaFavoritos"), [])
        self.assertEqual(pagina["pagina"], {"page": 1, "size": 2, "totalElementos": 3, "totalPaginas": 2})
        quitar = f"{RUTA}/me/favoritos/{ofertas[0]}"
        self.assertEqual(self.cliente.delete(quitar, headers=self.graduado()).status_code, 204)
        self.assertEqual(self.cliente.delete(quitar, headers=self.graduado()).status_code, 404)

    def test_elegibilidad(self):
        self.assertFalse(self.servicio.verificar_elegibilidad(GRADUADO)["elegible"])
        self.crear_perfil()
        resultado = self.servicio.verificar_elegibilidad(GRADUADO)
        self.assertTrue(resultado["elegible"])
        self.assertEqual(resultado["perfil"]["carrera"], "Ingeniería en Software")
        self.crear_perfil(disponible=False)
        self.assertFalse(self.servicio.verificar_elegibilidad(GRADUADO)["elegible"])
        with psycopg.connect(URL) as con:
            con.execute("UPDATE perfiles SET disponible = TRUE")
            con.execute("UPDATE padron SET habilitado = FALSE")
        resultado = self.servicio.verificar_elegibilidad(GRADUADO)
        self.assertEqual((resultado["elegible"], resultado["motivo"]),
                         (False, "El graduado no está habilitado en el padrón institucional."))


if __name__ == "__main__":
    unittest.main()
