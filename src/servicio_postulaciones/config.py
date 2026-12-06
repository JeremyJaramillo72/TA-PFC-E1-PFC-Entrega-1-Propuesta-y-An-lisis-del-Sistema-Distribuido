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
    perfiles_grpc: str
    ofertas_grpc: str
    # Resiliencia de las llamadas gRPC (ADR-004): plazo, reintentos y circuit breaker.
    grpc_plazo_seg: float
    grpc_reintentos: int
    grpc_espera_inicial_ms: int
    cb_umbral_fallos: int
    cb_recuperacion_seg: float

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

    def numero(nombre, defecto, tipo=float, minimo=0):
        try:
            valor = tipo(env.get(nombre) or defecto)
        except ValueError:
            raise ConfiguracionInvalida(f"{nombre} debe ser numérico") from None
        if valor < minimo:
            raise ConfiguracionInvalida(f"{nombre} debe ser mayor o igual a {minimo}")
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
        db_host=requerida("POSTULACIONES_DB_HOST"),
        db_port=entero("POSTULACIONES_DB_PORT", 5432),
        db_nombre=requerida("POSTULACIONES_DB_NAME"),
        db_usuario=requerida("POSTULACIONES_DB_USER"),
        db_contrasena=requerida("POSTULACIONES_DB_PASSWORD"),
        jwt_issuer=requerida("JWT_ISSUER"),
        jwt_audience=requerida("JWT_AUDIENCE"),
        ruta_clave_publica=requerida("JWT_PUBLIC_KEY_PATH"),
        rabbit_host=requerida("RABBITMQ_HOST"),
        rabbit_puerto=entero("RABBITMQ_AMQP_PORT", 5672),
        rabbit_usuario=requerida("RABBITMQ_DEFAULT_USER"),
        rabbit_contrasena=requerida("RABBITMQ_DEFAULT_PASS"),
        rabbit_exchange=env.get("RABBITMQ_EXCHANGE") or "bolsa.eventos",
        perfiles_grpc=requerida("PERFILES_GRPC_ADDR"),
        ofertas_grpc=requerida("OFERTAS_GRPC_ADDR"),
        grpc_plazo_seg=numero("GRPC_DEADLINE_SECONDS", 2.0, minimo=0.1),
        grpc_reintentos=numero("GRPC_MAX_RETRIES", 2, int),
        grpc_espera_inicial_ms=numero("GRPC_BACKOFF_INITIAL_MS", 200, int),
        cb_umbral_fallos=numero("CB_FAILURE_THRESHOLD", 5, int, minimo=1),
        cb_recuperacion_seg=numero("CB_RECOVERY_TIMEOUT_SEC", 30.0, minimo=1),
    )
