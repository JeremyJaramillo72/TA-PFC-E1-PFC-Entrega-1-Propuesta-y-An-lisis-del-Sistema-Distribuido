"""Pruebas unitarias de servicio-postulaciones (sin PostgreSQL ni RabbitMQ)."""
import tempfile
import unittest
import uuid
from datetime import datetime, timezone

import grpc
from fastapi.testclient import TestClient

from tests.ofertas_apoyo import (
    ADMIN, AUDIENCE, EMPRESA_A, GRADUADO, ISSUER, Firmante, errores_contrato, errores_evento,
)
from servicio_postulaciones import eventos
from servicio_postulaciones.app import crear_app
from servicio_postulaciones.clientes_grpc import (
    ABIERTO, CERRADO, SEMIABIERTO, CircuitBreaker, ClientesGrpc, DependenciaCaida, LlamadaResiliente,
    bolsa_uteq_pb2, bolsa_uteq_pb2_grpc,
)
from servicio_postulaciones.config import ConfiguracionInvalida, cargar_configuracion
from servicio_postulaciones.esquemas import TRANSICIONES, a_postulacion
from servicio_postulaciones.servicio import huella

OFERTA = uuid.UUID("3f2a9c10-1b7e-4c55-8f0d-6a1e2b3c4d05")


def entorno(ruta_publica: str, **cambios) -> dict:
    base = {
        "APP_ENV": "development",
        "POSTULACIONES_DB_HOST": "localhost",
        "POSTULACIONES_DB_NAME": "bd_postulaciones_test",
        "POSTULACIONES_DB_USER": "usr_test",
        "POSTULACIONES_DB_PASSWORD": "clave-ficticia",
        "JWT_ISSUER": ISSUER,
        "JWT_AUDIENCE": AUDIENCE,
        "JWT_PUBLIC_KEY_PATH": ruta_publica,
        "RABBITMQ_HOST": "localhost",
        "RABBITMQ_DEFAULT_USER": "usr_amqp_test",
        "RABBITMQ_DEFAULT_PASS": "clave-ficticia",
        "PERFILES_GRPC_ADDR": "localhost:50051",
        "OFERTAS_GRPC_ADDR": "localhost:50052",
        "GRPC_BACKOFF_INITIAL_MS": "1",
    }
    base.update(cambios)
    return base


def fila_postulacion(**cambios) -> dict:
    ahora = datetime(2026, 12, 2, 16, 30, tzinfo=timezone.utc)
    fila = {"id": uuid.uuid4(), "graduado_id": GRADUADO, "oferta_id": OFERTA, "empresa_id": EMPRESA_A,
            "carrera": "Ingeniería en Software", "estado": "ENVIADA", "creada_en": ahora}
    fila.update(cambios)
    return fila


class ErrorRpc(grpc.RpcError):
    def __init__(self, codigo):
        self._codigo = codigo

    def code(self):
        return self._codigo


class Reloj:
    def __init__(self):
        self.ahora = 0.0

    def __call__(self):
        return self.ahora


class TestConfiguracion(unittest.TestCase):
    def test_valores_de_resiliencia(self):
        config = cargar_configuracion(entorno("x.pem", GRPC_BACKOFF_INITIAL_MS=""))
        self.assertEqual((config.grpc_plazo_seg, config.grpc_reintentos, config.grpc_espera_inicial_ms),
                         (2.0, 2, 200))
        self.assertEqual((config.cb_umbral_fallos, config.cb_recuperacion_seg), (5, 30.0))
        for cambio in ({"GRPC_DEADLINE_SECONDS": "rapido"}, {"CB_FAILURE_THRESHOLD": "0"},
                       {"OFERTAS_GRPC_ADDR": ""}):
            with self.assertRaises(ConfiguracionInvalida):
                cargar_configuracion(entorno("x.pem", **cambio))


class TestCircuitBreaker(unittest.TestCase):
    def test_ciclo_completo(self):
        reloj = Reloj()
        breaker = CircuitBreaker(umbral=2, recuperacion_seg=30, reloj=reloj)
        breaker.fallo()
        self.assertEqual(breaker.estado, CERRADO)
        breaker.fallo()
        self.assertEqual(breaker.estado, ABIERTO)
        self.assertFalse(breaker.permitir())
        reloj.ahora = 30
        self.assertEqual(breaker.estado, SEMIABIERTO)
        # Solo una llamada de prueba a la vez.
        self.assertTrue(breaker.permitir())
        self.assertFalse(breaker.permitir())
        breaker.fallo()
        self.assertEqual(breaker.estado, ABIERTO)
        reloj.ahora = 60
        self.assertTrue(breaker.permitir())
        breaker.exito()
        self.assertEqual(breaker.estado, CERRADO)


class TestLlamadaResiliente(unittest.TestCase):
    def setUp(self):
        self.config = cargar_configuracion(entorno("x.pem", CB_FAILURE_THRESHOLD="2"))
        self.esperas = []
        self.llamada = LlamadaResiliente("servicio-prueba", self.config, dormir=self.esperas.append)

    def test_reintenta_fallos_transitorios(self):
        respuestas = [ErrorRpc(grpc.StatusCode.UNAVAILABLE), ErrorRpc(grpc.StatusCode.DEADLINE_EXCEEDED), "ok"]
        plazos = []

        def metodo(_solicitud, timeout, metadata):
            plazos.append(timeout)
            r = respuestas.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        self.assertEqual(self.llamada(metodo, None), "ok")
        self.assertEqual(plazos, [2.0, 2.0, 2.0])
        self.assertEqual(self.esperas, [0.001, 0.002])

    def test_abre_el_circuito_y_falla_rapido(self):
        llamadas = []

        def caido(_solicitud, timeout, metadata):
            llamadas.append(1)
            raise ErrorRpc(grpc.StatusCode.UNAVAILABLE)

        for _ in range(2):
            with self.assertRaises(DependenciaCaida):
                self.llamada(caido, None)
        self.assertEqual(len(llamadas), 6)
        with self.assertRaises(DependenciaCaida) as error:
            self.llamada(caido, None)
        self.assertIn("circuit breaker abierto", str(error.exception))
        self.assertEqual(len(llamadas), 6)

    def test_error_del_cliente_no_se_reintenta(self):
        def invalido(_solicitud, timeout, metadata):
            raise ErrorRpc(grpc.StatusCode.INVALID_ARGUMENT)

        with self.assertRaises(grpc.RpcError):
            self.llamada(invalido, None)
        self.assertEqual(self.esperas, [])
        self.assertEqual(self.llamada.breaker.fallos, 0)


class PerfilFalso(bolsa_uteq_pb2_grpc.PerfilServiceServicer):
    def VerificarElegibilidad(self, request, context):
        self.metadatos = dict(context.invocation_metadata())
        return bolsa_uteq_pb2.ElegibilidadResponse(
            elegible=True, nombre_completo="Graduado Demo", carrera="Ingeniería en Software", motivo="ok")


class OfertaFalsa(bolsa_uteq_pb2_grpc.OfertaServiceServicer):
    def VerificarVacante(self, request, context):
        if request.oferta_id != str(OFERTA):
            return bolsa_uteq_pb2.VacanteResponse(oferta_id=request.oferta_id, motivo="La oferta no existe.")
        return bolsa_uteq_pb2.VacanteResponse(
            disponible=True, oferta_id=request.oferta_id, titulo="Desarrollador Backend Junior",
            empresa_id=str(EMPRESA_A), estado=bolsa_uteq_pb2.APROBADA, fecha_cierre="2027-01-15")


class TestClientesGrpc(unittest.TestCase):
    """Llamadas reales por la red local contra servidores gRPC de prueba."""

    def setUp(self):
        from concurrent import futures
        self.perfil = PerfilFalso()
        servidor = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
        bolsa_uteq_pb2_grpc.add_PerfilServiceServicer_to_server(self.perfil, servidor)
        bolsa_uteq_pb2_grpc.add_OfertaServiceServicer_to_server(OfertaFalsa(), servidor)
        puerto = servidor.add_insecure_port("127.0.0.1:0")
        servidor.start()
        self.addCleanup(servidor.stop, None)
        direccion = f"127.0.0.1:{puerto}"
        config = cargar_configuracion(entorno("x.pem", PERFILES_GRPC_ADDR=direccion, OFERTAS_GRPC_ADDR=direccion))
        self.clientes = ClientesGrpc(config)
        self.addCleanup(self.clientes.cerrar)

    def test_elegibilidad_y_vacante(self):
        correlacion = str(uuid.uuid4())
        r = self.clientes.verificar_elegibilidad(GRADUADO, OFERTA, correlacion)
        self.assertEqual((r["elegible"], r["carrera"]), (True, "Ingeniería en Software"))
        self.assertEqual(self.perfil.metadatos["x-correlation-id"], correlacion)
        v = self.clientes.verificar_vacante(OFERTA, correlacion)
        self.assertEqual((v["existe"], v["disponible"], v["empresa_id"]), (True, True, str(EMPRESA_A)))
        self.assertFalse(self.clientes.verificar_vacante(uuid.uuid4(), correlacion)["existe"])


class TestReglasYEventos(unittest.TestCase):
    def test_transiciones(self):
        self.assertEqual(TRANSICIONES["ENVIADA"], {"EN_REVISION", "CERRADA"})
        self.assertEqual(TRANSICIONES["EN_REVISION"], {"SELECCIONADA", "CERRADA"})
        self.assertFalse(TRANSICIONES["SELECCIONADA"] | TRANSICIONES["CERRADA"])

    def test_huella_estable(self):
        self.assertEqual(huella(OFERTA), huella(uuid.UUID(str(OFERTA).upper())))
        self.assertNotEqual(huella(OFERTA), huella(uuid.uuid4()))

    def test_respuesta_cumple_contrato(self):
        fila = fila_postulacion()
        cuerpo = a_postulacion(fila, [{"estado": "ENVIADA", "cambiado_en": fila["creada_en"]}])
        self.assertEqual(errores_contrato(cuerpo, "Postulacion"), [])

    def test_eventos_cumplen_su_esquema(self):
        correlacion = str(uuid.uuid4())
        fila = fila_postulacion()
        registrada = eventos.postulacion_registrada(fila, correlacion)
        self.assertEqual(errores_evento(registrada, "postulacion_registrada.schema.json"), [])
        cambiada = eventos.postulacion_estado_cambiado(
            {**fila, "estado": "CERRADA"}, "ENVIADA", ADMIN, "SAGA_OFERTA_CERRADA", fila["creada_en"], correlacion)
        self.assertEqual(errores_evento(cambiada, "postulacion_estado_cambiado.schema.json"), [])


class TestApiSinBaseDeDatos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.firmante = Firmante(carpeta.name)
        config = cargar_configuracion(entorno(self.firmante.ruta_publica))
        self.cliente = TestClient(crear_app(config, procesos_fondo=False, clientes=object()))

    def test_sin_token_401(self):
        respuesta = self.cliente.post("/api/v1/postulaciones", json={"ofertaId": str(OFERTA)})
        self.assertEqual(respuesta.status_code, 401)

    def test_validaciones_400(self):
        cabecera = self.firmante.cabecera(GRADUADO, "GRADUADO")
        sin_clave = self.cliente.post("/api/v1/postulaciones", json={"ofertaId": str(OFERTA)}, headers=cabecera)
        self.assertEqual(sin_clave.status_code, 400)
        self.assertEqual(sin_clave.json()["detalles"][0]["campo"], "Idempotency-Key")
        mala = self.cliente.post("/api/v1/postulaciones", json={"ofertaId": "x"},
                                 headers={**cabecera, "Idempotency-Key": str(uuid.uuid4())})
        self.assertEqual(mala.json()["detalles"][0]["campo"], "ofertaId")
        estado = self.cliente.put(f"/api/v1/postulaciones/{uuid.uuid4()}/estado", json={"estado": "ENVIADA"},
                                  headers=self.firmante.cabecera(EMPRESA_A, "EMPRESA"))
        self.assertEqual(estado.status_code, 400)


if __name__ == "__main__":
    unittest.main()
