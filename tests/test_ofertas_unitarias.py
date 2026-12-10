"""Pruebas de servicio-ofertas que no necesitan PostgreSQL ni RabbitMQ."""
import tempfile
import unittest
import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import grpc
from fastapi.testclient import TestClient
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from pydantic import TypeAdapter, ValidationError

from tests.ofertas_apoyo import (
    ADMIN, EMPRESA_A, GRADUADO, Firmante, entorno, errores_contrato, errores_evento, oferta_valida,
)
from servicio_ofertas import base_datos, eventos
from servicio_ofertas.app import crear_app
from servicio_ofertas.config import ConfiguracionInvalida, cargar_configuracion
from servicio_ofertas.errores import DependenciaNoDisponible, NoAutenticado
from servicio_ofertas.esquemas import OfertaRequest, RevisionRequest
from servicio_ofertas.grpc_servidor import bolsa_uteq_pb2, bolsa_uteq_pb2_grpc, crear_servidor
from servicio_ofertas.seguridad import ClavePublica, Usuario, verificar_token
from servicio_ofertas.servicio import es_visible

HOY = date(2026, 12, 4)


def fila_oferta(**cambios) -> dict:
    ahora = datetime(2026, 12, 2, 15, 20, tzinfo=timezone.utc)
    fila = {
        "id": uuid.UUID("3f2a9c10-1b7e-4c55-8f0d-6a1e2b3c4d05"), "empresa_id": EMPRESA_A,
        "titulo": "Desarrollador Backend Junior", "descripcion": "Desarrollo de APIs REST en Python.",
        "carrera": "Ingeniería en Software", "requisitos": ["Python", "SQL"], "ubicacion": "Quevedo",
        "modalidad": "HIBRIDO", "origen": "INTERNA", "estado": "APROBADA",
        "fecha_cierre": HOY + timedelta(days=30), "fuente": None, "enlace_original": None,
        "creada_en": ahora, "actualizada_en": ahora,
    }
    fila.update(cambios)
    return fila


class CasoConClaves(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.firmante = Firmante(temporal.name)
        self.config = cargar_configuracion(entorno(self.firmante.ruta_publica))


class TestConfiguracion(CasoConClaves):
    def test_variable_obligatoria_ausente(self):
        for nombre in ("OFERTAS_DB_PASSWORD", "JWT_PUBLIC_KEY_PATH", "RABBITMQ_DEFAULT_PASS"):
            with self.subTest(nombre=nombre), self.assertRaises(ConfiguracionInvalida):
                cargar_configuracion(entorno("x.pem", **{nombre: ""}))

    def test_produccion_rechaza_valores_de_ejemplo(self):
        with self.assertRaises(ConfiguracionInvalida):
            cargar_configuracion(entorno("x.pem", APP_ENV="", OFERTAS_DB_PASSWORD="CHANGE_ME_DB"))
        self.assertTrue(cargar_configuracion(entorno("x.pem", OFERTAS_DB_PASSWORD="CHANGE_ME")).es_desarrollo)

    def test_puertos_y_valores_por_defecto(self):
        self.assertEqual((self.config.grpc_puerto, self.config.rabbit_exchange), (50052, "bolsa.eventos"))
        with self.assertRaises(ConfiguracionInvalida):
            cargar_configuracion(entorno("x.pem", GRPC_PORT="70000"))

    def test_repr_no_expone_contrasenas(self):
        self.assertNotIn("clave-ficticia", repr(self.config))


class TestSeguridad(CasoConClaves):
    def verificar(self, token):
        return verificar_token(self.config, ClavePublica(self.firmante.ruta_publica).obtener(), token)

    def test_token_valido(self):
        usuario = self.verificar(self.firmante.token(EMPRESA_A, "EMPRESA"))
        self.assertEqual(usuario, Usuario(EMPRESA_A, "EMPRESA"))

    def test_tokens_invalidos_responden_no_autenticado(self):
        vencido = datetime.now(timezone.utc) - timedelta(minutes=1)
        casos = {
            "emisor": self.firmante.token(ADMIN, "ADMIN", iss="https://otro"),
            "audiencia": self.firmante.token(ADMIN, "ADMIN", aud="otra-api"),
            "vencido": self.firmante.token(ADMIN, "ADMIN", exp=vencido),
            "rol desconocido": self.firmante.token(ADMIN, "ROOT"),
            "sub no es uuid": self.firmante.token("admin", "ADMIN"),
            "sin rol": self.firmante.token(ADMIN, None),
            "texto": "no-es-un-jwt",
        }
        for caso, token in casos.items():
            with self.subTest(caso=caso), self.assertRaises(NoAutenticado):
                self.verificar(token)

    def test_hs256_con_la_clave_publica_no_se_acepta(self):
        import jwt
        with open(self.firmante.ruta_publica, "rb") as archivo:
            publica = archivo.read()
        datos = {"sub": str(ADMIN), "iss": self.config.jwt_issuer, "aud": self.config.jwt_audience,
                 "role": "ADMIN", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
        try:
            falso = jwt.encode(datos, publica, algorithm="HS256")
        except jwt.InvalidKeyError:
            return  # PyJWT ya impide firmar HS256 con una clave PEM.
        with self.assertRaises(NoAutenticado):
            self.verificar(falso)

    def test_clave_publica_ausente_es_temporal(self):
        with self.assertRaises(DependenciaNoDisponible):
            ClavePublica("no-existe.pem").obtener()


class TestEsquemas(unittest.TestCase):
    def test_oferta_valida_y_fecha_como_texto(self):
        oferta = OfertaRequest.model_validate(oferta_valida(fechaCierre="2027-01-15"))
        self.assertEqual(oferta.fechaCierre, date(2027, 1, 15))

    def test_oferta_invalida(self):
        casos = {
            "titulo en blanco": oferta_valida(titulo="       "),
            "campo extra": oferta_valida(empresaId=str(EMPRESA_A)),
            "sin requisitos": oferta_valida(requisitos=[]),
            "modalidad": oferta_valida(modalidad="VIRTUAL"),
            "fecha": oferta_valida(fechaCierre="15/01/2027"),
            "numero como texto": oferta_valida(titulo=12345),
        }
        for caso, datos in casos.items():
            with self.subTest(caso=caso), self.assertRaises(ValidationError):
                OfertaRequest.model_validate(datos)

    def test_revision_exige_motivo_solo_al_rechazar(self):
        adaptador = TypeAdapter(RevisionRequest)
        self.assertIsNone(adaptador.validate_python({"decision": "APROBADA"}).motivo)
        for datos in ({"decision": "RECHAZADA"}, {"decision": "RECHAZADA", "motivo": "no"},
                      {"decision": "PENDIENTE_VALIDACION"}):
            with self.subTest(datos=datos), self.assertRaises(ValidationError):
                adaptador.validate_python(datos)


class TestVisibilidad(unittest.TestCase):
    def test_reglas_por_rol(self):
        aprobada = fila_oferta()
        pendiente = fila_oferta(estado="PENDIENTE_VALIDACION")
        vencida = fila_oferta(fecha_cierre=HOY - timedelta(days=1))
        graduado, empresa = Usuario(GRADUADO, "GRADUADO"), Usuario(EMPRESA_A, "EMPRESA")
        otra_empresa, admin = Usuario(uuid.uuid4(), "EMPRESA"), Usuario(ADMIN, "ADMIN")
        self.assertTrue(es_visible(graduado, aprobada, HOY))
        self.assertTrue(es_visible(graduado, fila_oferta(fecha_cierre=HOY), HOY))
        self.assertFalse(es_visible(graduado, pendiente, HOY))
        self.assertFalse(es_visible(graduado, vencida, HOY))
        self.assertTrue(es_visible(empresa, pendiente, HOY))
        self.assertFalse(es_visible(otra_empresa, pendiente, HOY))
        self.assertTrue(es_visible(admin, vencida, HOY))

    def test_sql_del_listado(self):
        where, parametros = base_datos.condiciones_listado(
            {"rol": "GRADUADO", "usuario_id": GRADUADO, "hoy": HOY}, {"estado": "RECHAZADA"}
        )
        # El filtro estado se suma a la visibilidad: nunca la amplía.
        self.assertIn("estado = 'APROBADA'", where)
        self.assertIn("AND estado = %s", where)
        self.assertEqual(parametros, [HOY, "RECHAZADA"])
        where, parametros = base_datos.condiciones_listado(
            {"rol": "EMPRESA", "usuario_id": EMPRESA_A, "hoy": HOY}, {"texto": "100%_dev"}
        )
        self.assertIn("OR empresa_id = %s", where)
        self.assertEqual(parametros[2:], [r"%100\%\_dev%"] * 2)
        self.assertEqual(base_datos.condiciones_listado({"rol": "ADMIN"}, {}), ("", []))


class TestEventos(unittest.TestCase):
    CORRELACION = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"

    def test_oferta_aprobada_cumple_su_esquema(self):
        revision = {"revisada_por": ADMIN, "revisada_en": datetime.now(timezone.utc)}
        evento = eventos.oferta_aprobada(fila_oferta(), revision, self.CORRELACION)
        self.assertEqual(errores_evento(evento, "oferta_aprobada.schema.json"), [])

    def test_oferta_cerrada_cumple_su_esquema(self):
        for rol, motivo in (("EMPRESA", "CIERRE_MANUAL"), ("ADMIN", "BAJA_ADMINISTRATIVA")):
            evento = eventos.oferta_cerrada(fila_oferta(estado="CERRADA"), ADMIN, rol, motivo, self.CORRELACION)
            self.assertEqual(errores_evento(evento, "oferta_cerrada.schema.json"), [])

    def test_cada_evento_tiene_identificador_propio(self):
        a = eventos.sobre("oferta.cerrada", self.CORRELACION, {})
        b = eventos.sobre("oferta.cerrada", self.CORRELACION, {})
        self.assertNotEqual(a["eventId"], b["eventId"])


class TestApiSinBaseDeDatos(CasoConClaves):
    """Casos que se resuelven antes de consultar bd_ofertas (sin abrir el pool)."""

    def setUp(self):
        super().setUp()
        self.cliente = TestClient(crear_app(self.config, procesos_fondo=False))

    def assertError(self, respuesta, status, codigo):
        self.assertEqual(respuesta.status_code, status)
        self.assertEqual(respuesta.json()["codigo"], codigo)
        self.assertEqual(errores_contrato(respuesta.json(), "ErrorResponse"), [])

    def test_sin_token_401_aunque_el_cuerpo_sea_invalido(self):
        for respuesta in (self.cliente.get("/api/v1/ofertas"),
                          self.cliente.post("/api/v1/ofertas", json={}),
                          self.cliente.get("/api/v1/ofertas/no-es-uuid"),
                          self.cliente.get("/api/v1/ofertas", headers={"Authorization": "Basic abc"})):
            self.assertError(respuesta, 401, "NO_AUTENTICADO")

    def test_rol_no_autorizado_403(self):
        graduado = self.firmante.cabecera(GRADUADO, "GRADUADO")
        oferta = f"/api/v1/ofertas/{uuid.uuid4()}"
        casos = (
            self.cliente.post("/api/v1/ofertas", json=oferta_valida(), headers=graduado),
            self.cliente.post("/api/v1/ofertas", json=oferta_valida(), headers=self.firmante.cabecera(ADMIN, "ADMIN")),
            self.cliente.put(oferta, json=oferta_valida(), headers=graduado),
            self.cliente.delete(oferta, headers=graduado),
            self.cliente.post(oferta + "/revisiones", json={"decision": "APROBADA"},
                              headers=self.firmante.cabecera(EMPRESA_A, "EMPRESA")),
        )
        for respuesta in casos:
            self.assertError(respuesta, 403, "ACCESO_DENEGADO")

    def test_solicitud_invalida_400_sin_devolver_valores(self):
        empresa = self.firmante.cabecera(EMPRESA_A, "EMPRESA")
        respuesta = self.client_post(oferta_valida(titulo="", fechaCierre="mañana"), empresa)
        self.assertError(respuesta, 400, "SOLICITUD_INVALIDA")
        self.assertEqual({d["campo"] for d in respuesta.json()["detalles"]}, {"titulo", "fechaCierre"})
        self.assertNotIn("mañana", respuesta.text)
        for ruta in ("/api/v1/ofertas?size=101", "/api/v1/ofertas?page=0", "/api/v1/ofertas?modalidad=X",
                     "/api/v1/ofertas/123"):
            with self.subTest(ruta=ruta):
                self.assertError(self.cliente.get(ruta, headers=empresa), 400, "SOLICITUD_INVALIDA")

    def test_fecha_de_cierre_debe_ser_futura(self):
        empresa = self.firmante.cabecera(EMPRESA_A, "EMPRESA")
        respuesta = self.client_post(oferta_valida(fechaCierre="2020-01-01"), empresa)
        self.assertError(respuesta, 400, "SOLICITUD_INVALIDA")
        self.assertEqual(respuesta.json()["detalles"][0]["campo"], "fechaCierre")

    def test_revision_con_decision_desconocida(self):
        admin = self.firmante.cabecera(ADMIN, "ADMIN")
        respuesta = self.cliente.post(f"/api/v1/ofertas/{uuid.uuid4()}/revisiones",
                                      json={"decision": "QUIZAS"}, headers=admin)
        self.assertError(respuesta, 400, "SOLICITUD_INVALIDA")
        self.assertEqual(respuesta.json()["detalles"], [{"campo": "decision", "mensaje": "El valor no es válido."}])

    def test_correlation_id_se_conserva_o_se_genera(self):
        propio = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"
        respuesta = self.cliente.get("/api/v1/ofertas", headers={"X-Correlation-ID": propio})
        self.assertEqual(respuesta.headers["X-Correlation-ID"], propio)
        self.assertEqual(respuesta.json()["correlationId"], propio)
        generado = self.cliente.get("/api/v1/ofertas", headers={"X-Correlation-ID": "<script>"})
        self.assertEqual(str(uuid.UUID(generado.headers["X-Correlation-ID"])), generado.headers["X-Correlation-ID"])

    def test_cabecera_replica_presente(self):
        respuesta = self.cliente.get("/api/v1/ofertas")
        self.assertTrue(respuesta.headers.get("X-Replica-Host"))

    def test_pool_timeout_en_api_y_health_responden_503(self):
        empresa = self.firmante.cabecera(EMPRESA_A, "EMPRESA")
        with patch("servicio_ofertas.app.base_datos.comprobar", side_effect=PoolTimeout("sin conexion")):
            salud = self.cliente.get("/health")
        self.assertEqual(salud.status_code, 503)
        self.assertEqual(salud.json(), {"status": "DOWN", "servicio": "servicio-ofertas", "baseDatos": "DOWN"})

        with patch("servicio_ofertas.app.ServicioOfertas.listar", side_effect=PoolTimeout("sin conexion")):
            api = self.cliente.get("/api/v1/ofertas", headers=empresa)
        self.assertError(api, 503, "SERVICIO_NO_DISPONIBLE")
        self.assertEqual(api.headers.get("Retry-After"), "30")

    def client_post(self, datos, cabeceras):
        return self.cliente.post("/api/v1/ofertas", json=datos, headers=cabeceras)


class ServicioFalso:
    def __init__(self, resultado=None, error=None):
        self.resultado, self.error = resultado, error

    def verificar_vacante(self, oferta_id):
        if self.error:
            raise self.error
        return self.resultado


class TestGrpcVerificarVacante(unittest.TestCase):
    def consultar(self, servicio, oferta_id):
        servidor, puerto = crear_servidor(servicio, 0, host="127.0.0.1")
        servidor.start()
        self.addCleanup(servidor.stop, None)
        with grpc.insecure_channel(f"127.0.0.1:{puerto}") as canal:
            stub = bolsa_uteq_pb2_grpc.OfertaServiceStub(canal)
            return stub.VerificarVacante(bolsa_uteq_pb2.ConsultaVacanteRequest(oferta_id=oferta_id), timeout=2)

    def test_vacante_disponible(self):
        oferta = fila_oferta()
        respuesta = self.consultar(ServicioFalso({"disponible": True, "oferta": oferta, "motivo": "ok"}),
                                   str(oferta["id"]))
        self.assertTrue(respuesta.disponible)
        self.assertEqual(respuesta.estado, bolsa_uteq_pb2.APROBADA)
        self.assertEqual((respuesta.empresa_id, respuesta.fecha_cierre),
                         (str(EMPRESA_A), oferta["fecha_cierre"].isoformat()))

    def test_oferta_inexistente_usa_estado_cero(self):
        respuesta = self.consultar(ServicioFalso({"disponible": False, "oferta": None, "motivo": "no"}),
                                   str(uuid.uuid4()))
        self.assertFalse(respuesta.disponible)
        self.assertEqual(respuesta.estado, bolsa_uteq_pb2.ESTADO_OFERTA_NO_ESPECIFICADO)

    def test_identificador_invalido_y_base_caida(self):
        with self.assertRaises(grpc.RpcError) as error:
            self.consultar(ServicioFalso(), "OFERTA-1")
        self.assertEqual(error.exception.code(), grpc.StatusCode.INVALID_ARGUMENT)
        with self.assertRaises(grpc.RpcError) as error:
            self.consultar(ServicioFalso(error=OperationalError("caida")), str(uuid.uuid4()))
        self.assertEqual(error.exception.code(), grpc.StatusCode.UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
