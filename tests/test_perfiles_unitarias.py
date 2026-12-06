"""Pruebas unitarias de servicio-perfiles (sin PostgreSQL ni RabbitMQ)."""
import json
import tempfile
import unittest
import uuid

import grpc
from fastapi.testclient import TestClient

from tests.ofertas_apoyo import ADMIN, AUDIENCE, EMPRESA_A, GRADUADO, ISSUER, Firmante
from servicio_perfiles.app import crear_app
from servicio_perfiles.config import ConfiguracionInvalida, cargar_configuracion
from servicio_perfiles.consumidor import ACK, DESCARTAR, INTENTOS_MAXIMOS, REINTENTAR, Consumidor
from servicio_perfiles.errores import SolicitudInvalida
from servicio_perfiles.esquemas import PerfilRequest
from servicio_perfiles.grpc_servidor import bolsa_uteq_pb2, bolsa_uteq_pb2_grpc, crear_servidor
from servicio_perfiles.seguridad import verificar_token
from servicio_perfiles.servicio import validar_pdf
from psycopg import OperationalError
from pydantic import ValidationError


def entorno(ruta_publica: str, **cambios) -> dict:
    base = {
        "APP_ENV": "development",
        "PERFILES_DB_HOST": "localhost",
        "PERFILES_DB_NAME": "bd_perfiles_test",
        "PERFILES_DB_USER": "usr_test",
        "PERFILES_DB_PASSWORD": "clave-ficticia",
        "JWT_ISSUER": ISSUER,
        "JWT_AUDIENCE": AUDIENCE,
        "JWT_PUBLIC_KEY_PATH": ruta_publica,
        "RABBITMQ_HOST": "localhost",
        "RABBITMQ_DEFAULT_USER": "usr_amqp_test",
        "RABBITMQ_DEFAULT_PASS": "clave-ficticia",
        "DEMO_GRAD_EMAIL": "Graduado.Demo@uteq.edu.ec",
    }
    base.update(cambios)
    return base


class CasoConClaves(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.firmante = Firmante(carpeta.name)
        self.config = cargar_configuracion(entorno(self.firmante.ruta_publica))


class TestConfiguracion(CasoConClaves):
    def test_valores_por_defecto_y_correo_demo(self):
        self.assertEqual(self.config.grpc_puerto, 50051)
        self.assertEqual(self.config.rabbit_exchange, "bolsa.eventos")
        self.assertEqual(self.config.correo_graduado_demo, "graduado.demo@uteq.edu.ec")
        self.assertNotIn("clave-ficticia", repr(self.config))

    def test_produccion_rechaza_valores_de_ejemplo(self):
        with self.assertRaises(ConfiguracionInvalida):
            cargar_configuracion(entorno("x.pem", APP_ENV="production", PERFILES_DB_PASSWORD="CHANGE_ME_1"))
        with self.assertRaises(ConfiguracionInvalida):
            cargar_configuracion(entorno("x.pem", PERFILES_DB_HOST=""))


class TestSeguridadYEsquemas(CasoConClaves):
    def test_el_correo_del_token_se_normaliza(self):
        clave = self.firmante.privada.public_key()
        token = self.firmante.token(GRADUADO, "GRADUADO", email="Graduado.Demo@UTEQ.edu.ec")
        usuario = verificar_token(self.config, clave, token)
        self.assertEqual((usuario.id, usuario.correo), (GRADUADO, "graduado.demo@uteq.edu.ec"))
        sin_correo = verificar_token(self.config, clave, self.firmante.token(GRADUADO, "GRADUADO"))
        self.assertIsNone(sin_correo.correo)

    def test_perfil_request(self):
        datos = PerfilRequest.model_validate({"habilidades": [" Python "], "disponible": True})
        self.assertEqual(datos.habilidades, ["Python"])
        for invalido in (
            {"habilidades": ["x" * 61], "disponible": True},
            {"habilidades": ["Python"] * 51, "disponible": True},
            {"habilidades": [""], "disponible": True},
            {"habilidades": [], "disponible": "si"},
            {"habilidades": [], "disponible": True, "nombre": "Otro"},
        ):
            with self.assertRaises(ValidationError):
                PerfilRequest.model_validate(invalido)

    def test_solo_se_aceptan_pdf(self):
        validar_pdf(b"%PDF-1.7 contenido")
        with self.assertRaises(SolicitudInvalida):
            validar_pdf(b"MZ ejecutable")


class TestApiSinBaseDeDatos(CasoConClaves):
    def setUp(self):
        super().setUp()
        self.cliente = TestClient(crear_app(self.config, procesos_fondo=False))

    def test_sin_token_401(self):
        respuesta = self.cliente.get("/api/v1/perfiles/me")
        self.assertEqual(respuesta.status_code, 401)
        self.assertEqual(respuesta.json()["codigo"], "NO_AUTENTICADO")

    def test_roles_no_autorizados_403(self):
        casos = [
            ("get", "/api/v1/perfiles/me", EMPRESA_A, "EMPRESA"),
            ("put", "/api/v1/perfiles/me/cv", ADMIN, "ADMIN"),
            ("get", f"/api/v1/perfiles/{EMPRESA_A}", GRADUADO, "GRADUADO"),
        ]
        for metodo, ruta, usuario, rol in casos:
            respuesta = getattr(self.cliente, metodo)(ruta, headers=self.firmante.cabecera(usuario, rol))
            self.assertEqual(respuesta.status_code, 403, ruta)
            self.assertEqual(respuesta.json()["codigo"], "ACCESO_DENEGADO")

    def test_cv_tipo_y_tamano(self):
        cabecera = self.firmante.cabecera(GRADUADO, "GRADUADO")
        texto = self.cliente.put("/api/v1/perfiles/me/cv", content=b"%PDF-1.4",
                                 headers={**cabecera, "Content-Type": "text/plain"})
        self.assertEqual(texto.status_code, 400)
        grande = self.cliente.put("/api/v1/perfiles/me/cv", content=b"%PDF-" + b"0" * (5 * 1024 * 1024),
                                  headers={**cabecera, "Content-Type": "application/pdf"})
        self.assertEqual(grande.status_code, 413)
        self.assertEqual(grande.json()["codigo"], "ARCHIVO_DEMASIADO_GRANDE")

    def test_identificador_invalido_400(self):
        respuesta = self.cliente.get("/api/v1/perfiles/no-es-uuid", headers=self.firmante.cabecera(ADMIN, "ADMIN"))
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json()["detalles"][0]["campo"], "graduadoId")


class TestConsumidor(CasoConClaves):
    def evento(self, **cambios):
        datos = {"eventId": str(uuid.uuid4()), "eventType": "postulacion.registrada", "payload": {}}
        datos.update(cambios)
        return json.dumps(datos).encode()

    def test_decisiones(self):
        llamadas = []
        consumidor = Consumidor(self.config, {"postulacion.registrada": lambda e: llamadas.append(e) or True})
        self.assertEqual(consumidor.procesar(self.evento()), ACK)
        self.assertEqual(len(llamadas), 1)
        self.assertEqual(consumidor.procesar(b"no es json"), DESCARTAR)
        self.assertEqual(consumidor.procesar(self.evento(eventType="otro.evento")), DESCARTAR)
        self.assertEqual(consumidor.procesar(self.evento(eventId="123")), DESCARTAR)

    def test_reintenta_si_la_base_falla_y_luego_descarta(self):
        def falla(_evento):
            raise OperationalError("bd caída")

        consumidor = Consumidor(self.config, {"postulacion.registrada": falla})
        cuerpo = self.evento()
        decisiones = [consumidor.procesar(cuerpo) for _ in range(INTENTOS_MAXIMOS)]
        self.assertEqual(decisiones, [REINTENTAR] * (INTENTOS_MAXIMOS - 1) + [DESCARTAR])


class ServicioFalso:
    def __init__(self, resultado=None, error=None):
        self.resultado, self.error = resultado, error

    def verificar_elegibilidad(self, graduado_id):
        if self.error:
            raise self.error
        return self.resultado


class TestGrpcVerificarElegibilidad(unittest.TestCase):
    def llamar(self, servicio, identificador):
        servidor, puerto = crear_servidor(servicio, 0, "127.0.0.1")
        servidor.start()
        self.addCleanup(servidor.stop, None)
        canal = grpc.insecure_channel(f"127.0.0.1:{puerto}")
        self.addCleanup(canal.close)
        stub = bolsa_uteq_pb2_grpc.PerfilServiceStub(canal)
        return stub.VerificarElegibilidad(
            bolsa_uteq_pb2.ConsultaGraduadoRequest(cedula_o_id=identificador, codigo_oferta="x"), timeout=5
        )

    def test_elegible(self):
        perfil = {"nombre_completo": "Graduado Demo", "carrera": "Ingeniería en Software"}
        r = self.llamar(ServicioFalso({"elegible": True, "perfil": perfil, "motivo": "ok"}), str(GRADUADO))
        self.assertEqual((r.elegible, r.nombre_completo, r.carrera), (True, "Graduado Demo", "Ingeniería en Software"))

    def test_sin_perfil(self):
        r = self.llamar(ServicioFalso({"elegible": False, "perfil": None, "motivo": "Sin perfil"}), str(GRADUADO))
        self.assertEqual((r.elegible, r.nombre_completo, r.motivo), (False, "", "Sin perfil"))

    def test_identificador_invalido_y_base_caida(self):
        with self.assertRaises(grpc.RpcError) as error:
            self.llamar(ServicioFalso(), "GRAD-TEST-001")
        self.assertEqual(error.exception.code(), grpc.StatusCode.INVALID_ARGUMENT)
        with self.assertRaises(grpc.RpcError) as error:
            self.llamar(ServicioFalso(error=OperationalError("caída")), str(GRADUADO))
        self.assertEqual(error.exception.code(), grpc.StatusCode.UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
