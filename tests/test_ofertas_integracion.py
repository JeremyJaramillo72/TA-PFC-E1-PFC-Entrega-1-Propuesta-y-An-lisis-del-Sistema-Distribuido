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

if __name__ == "__main__":
    unittest.main()
