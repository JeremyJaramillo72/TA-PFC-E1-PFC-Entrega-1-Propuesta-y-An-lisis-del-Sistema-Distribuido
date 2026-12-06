"""Configuración leída solo desde variables de entorno (ver .env.example).

No existen valores por defecto para credenciales: si falta una, el servicio no arranca.
"""
import os
from dataclasses import dataclass, field

MARCADOR = "CHANGE_ME"


class ConfiguracionInvalida(RuntimeError):
    pass


@dataclass(frozen=True)
class Configuracion:
    entorno: str
    db_host: str
    db_port: int
    db_nombre: str
    db_usuario: str
    db_contrasena: str = field(repr=False)
    jwt_issuer: str
    jwt_audience: str
    ruta_clave_publica: str
    rabbit_host: str
    rabbit_puerto: int
    rabbit_usuario: str
    rabbit_contrasena: str = field(repr=False)
    rabbit_exchange: str
    grpc_puerto: int
    # Correo del graduado de demostración que se agrega al padrón solo en desarrollo.
    correo_graduado_demo: str = ""

    @property
    def es_desarrollo(self) -> bool:
        return self.entorno == "development"


def cargar_configuracion(env=None) -> Configuracion:
    env = os.environ if env is None else env
    # Sin APP_ENV se asume producción: es la opción más restrictiva.
    entorno = env.get("APP_ENV") or "production"

    def requerida(nombre):
        valor = env.get(nombre, "").strip()
        if not valor:
            raise ConfiguracionInvalida(f"Falta la variable de entorno {nombre}")
        if entorno != "development" and MARCADOR in valor:
            raise ConfiguracionInvalida(f"{nombre} conserva el valor de ejemplo")
        return valor

    def entero(nombre, defecto):
        try:
            valor = int(env.get(nombre) or defecto)
        except ValueError:
            raise ConfiguracionInvalida(f"{nombre} debe ser un número entero") from None
        if not 0 < valor < 65536:
            raise ConfiguracionInvalida(f"{nombre} debe ser un puerto válido")
        return valor

    return Configuracion(
        entorno=entorno,
        db_host=requerida("PERFILES_DB_HOST"),
        db_port=entero("PERFILES_DB_PORT", 5432),
        db_nombre=requerida("PERFILES_DB_NAME"),
        db_usuario=requerida("PERFILES_DB_USER"),
        db_contrasena=requerida("PERFILES_DB_PASSWORD"),
        jwt_issuer=requerida("JWT_ISSUER"),
        jwt_audience=requerida("JWT_AUDIENCE"),
        ruta_clave_publica=requerida("JWT_PUBLIC_KEY_PATH"),
        rabbit_host=requerida("RABBITMQ_HOST"),
        rabbit_puerto=entero("RABBITMQ_AMQP_PORT", 5672),
        rabbit_usuario=requerida("RABBITMQ_DEFAULT_USER"),
        rabbit_contrasena=requerida("RABBITMQ_DEFAULT_PASS"),
        rabbit_exchange=env.get("RABBITMQ_EXCHANGE") or "bolsa.eventos",
        grpc_puerto=entero("GRPC_PORT", 50051),
        correo_graduado_demo=(env.get("DEMO_GRAD_EMAIL") or "").strip().lower(),
    )
