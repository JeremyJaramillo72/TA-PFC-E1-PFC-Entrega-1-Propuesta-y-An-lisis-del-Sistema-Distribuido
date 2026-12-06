"""Clientes gRPC hacia PerfilService y OfertaService con resiliencia (ADR-004, RNF-03).

Cada llamada tiene plazo (deadline). Los fallos transitorios se reintentan con espera
exponencial y, si se acumulan, el circuit breaker se abre y responde de inmediato sin
esperar al servicio caído hasta que pase el tiempo de recuperación.
"""
import logging
import sys
import threading
import time
from pathlib import Path

import grpc

# Los stubs generados importan bolsa_uteq_pb2 como módulo de primer nivel. En Docker la
# carpeta ya está en PYTHONPATH; en local se agrega src/generated.
_GENERADOS = Path(__file__).resolve().parent.parent / "generated"
if _GENERADOS.is_dir() and str(_GENERADOS) not in sys.path:
    sys.path.append(str(_GENERADOS))

import bolsa_uteq_pb2  # noqa: E402
import bolsa_uteq_pb2_grpc  # noqa: E402

from .config import Configuracion  # noqa: E402

logger = logging.getLogger("servicio_postulaciones.grpc")

# Solo estos códigos indican un fallo transitorio que vale la pena reintentar.
REINTENTABLES = {grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED}
CERRADO, ABIERTO, SEMIABIERTO = "CERRADO", "ABIERTO", "SEMIABIERTO"


class DependenciaCaida(Exception):
    """El servicio remoto no respondió o el circuit breaker está abierto."""

    def __init__(self, servicio: str, motivo: str):
        super().__init__(f"{servicio}: {motivo}")
        self.servicio = servicio


class CircuitBreaker:
    def __init__(self, umbral: int, recuperacion_seg: float, reloj=time.monotonic):
        self.umbral = umbral
        self.recuperacion = recuperacion_seg
        self.reloj = reloj
        self.fallos = 0
        self.abierto_desde = None
        self._prueba_en_curso = False
        self._candado = threading.Lock()

    @property
    def estado(self) -> str:
        if self.abierto_desde is None:
            return CERRADO
        if self.reloj() - self.abierto_desde >= self.recuperacion:
            return SEMIABIERTO
        return ABIERTO

    def permitir(self) -> bool:
        """En SEMIABIERTO deja pasar una sola llamada de prueba."""
        with self._candado:
            estado = self.estado
            if estado == CERRADO:
                return True
            if estado == SEMIABIERTO and not self._prueba_en_curso:
                self._prueba_en_curso = True
                return True
            return False

    def exito(self) -> None:
        with self._candado:
            self.fallos = 0
            self.abierto_desde = None
            self._prueba_en_curso = False

    def fallo(self) -> None:
        with self._candado:
            self.fallos += 1
            if self._prueba_en_curso or self.fallos >= self.umbral:
                self.abierto_desde = self.reloj()
            self._prueba_en_curso = False


class LlamadaResiliente:
    """Ejecuta una llamada unaria con plazo, reintentos y circuit breaker."""

    def __init__(self, nombre: str, config: Configuracion, dormir=time.sleep):
        self.nombre = nombre
        self.plazo = config.grpc_plazo_seg
        self.reintentos = config.grpc_reintentos
        self.espera_inicial = config.grpc_espera_inicial_ms / 1000
        self.breaker = CircuitBreaker(config.cb_umbral_fallos, config.cb_recuperacion_seg)
        self.dormir = dormir

    def __call__(self, metodo, solicitud, metadatos=()):
        if not self.breaker.permitir():
            raise DependenciaCaida(self.nombre, "circuit breaker abierto")
        ultimo = None
        for intento in range(self.reintentos + 1):
            if intento:
                self.dormir(self.espera_inicial * 2 ** (intento - 1))
            try:
                respuesta = metodo(solicitud, timeout=self.plazo, metadata=metadatos)
            except grpc.RpcError as error:
                if error.code() not in REINTENTABLES:
                    # Un error del cliente (p. ej. INVALID_ARGUMENT) no indica que el servicio esté caído.
                    self.breaker.exito()
                    raise
                ultimo = error.code().name
                logger.warning("%s respondió %s (intento %s)", self.nombre, ultimo, intento + 1)
                continue
            self.breaker.exito()
            return respuesta
        self.breaker.fallo()
        raise DependenciaCaida(self.nombre, ultimo or "sin respuesta")


class ClientesGrpc:
    def __init__(self, config: Configuracion, canal_perfiles=None, canal_ofertas=None):
        self._canales = [
            canal_perfiles or grpc.insecure_channel(config.perfiles_grpc),
            canal_ofertas or grpc.insecure_channel(config.ofertas_grpc),
        ]
        self._perfiles = bolsa_uteq_pb2_grpc.PerfilServiceStub(self._canales[0])
        self._ofertas = bolsa_uteq_pb2_grpc.OfertaServiceStub(self._canales[1])
        self.llamada_perfiles = LlamadaResiliente("servicio-perfiles", config)
        self.llamada_ofertas = LlamadaResiliente("servicio-ofertas", config)

    def verificar_elegibilidad(self, graduado_id, oferta_id, correlation_id: str) -> dict:
        r = self.llamada_perfiles(
            self._perfiles.VerificarElegibilidad,
            bolsa_uteq_pb2.ConsultaGraduadoRequest(cedula_o_id=str(graduado_id), codigo_oferta=str(oferta_id)),
            (("x-correlation-id", correlation_id),),
        )
        return {"elegible": r.elegible, "nombre": r.nombre_completo, "carrera": r.carrera, "motivo": r.motivo}

    def verificar_vacante(self, oferta_id, correlation_id: str) -> dict:
        r = self.llamada_ofertas(
            self._ofertas.VerificarVacante,
            bolsa_uteq_pb2.ConsultaVacanteRequest(oferta_id=str(oferta_id)),
            (("x-correlation-id", correlation_id),),
        )
        return {
            "existe": r.estado != bolsa_uteq_pb2.ESTADO_OFERTA_NO_ESPECIFICADO,
            "disponible": r.disponible,
            "empresa_id": r.empresa_id,
            "titulo": r.titulo,
            "motivo": r.motivo,
        }

    def cerrar(self) -> None:
        for canal in self._canales:
            canal.close()
