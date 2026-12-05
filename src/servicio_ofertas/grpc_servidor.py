"""Servidor gRPC interno OfertaService (puerto 50052, ADR-004).

Solo lo consume servicio-postulaciones dentro de net_servicios; no se publica por Kong.
"""
import logging
import sys
import uuid
from concurrent import futures
from pathlib import Path

import grpc
from psycopg import Error as ErrorBaseDatos
from psycopg_pool import PoolTimeout

# Los stubs generados importan bolsa_uteq_pb2 como módulo de primer nivel. En Docker la
# carpeta ya está en PYTHONPATH; en local se agrega src/generated.
_GENERADOS = Path(__file__).resolve().parent.parent / "generated"
if _GENERADOS.is_dir() and str(_GENERADOS) not in sys.path:
    sys.path.append(str(_GENERADOS))

import bolsa_uteq_pb2  # noqa: E402
import bolsa_uteq_pb2_grpc  # noqa: E402

logger = logging.getLogger("servicio_ofertas.grpc")
HILOS = 8


class OfertaServicer(bolsa_uteq_pb2_grpc.OfertaServiceServicer):
    def __init__(self, servicio):
        self.servicio = servicio

    def VerificarVacante(self, request, context):
        try:
            oferta_id = uuid.UUID(request.oferta_id)
        except ValueError:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "oferta_id debe ser un UUID.")
        try:
            resultado = self.servicio.verificar_vacante(oferta_id)
        except (ErrorBaseDatos, PoolTimeout):
            logger.error("bd_ofertas no disponible al verificar la vacante %s", oferta_id)
            context.abort(grpc.StatusCode.UNAVAILABLE, "bd_ofertas no disponible.")
        return respuesta_vacante(str(oferta_id), resultado)


def respuesta_vacante(oferta_id: str, resultado: dict):
    oferta = resultado["oferta"]
    if oferta is None:
        # El valor 0 del enum representa la oferta inexistente (proto/bolsa_uteq.proto).
        return bolsa_uteq_pb2.VacanteResponse(
            disponible=False,
            oferta_id=oferta_id,
            estado=bolsa_uteq_pb2.ESTADO_OFERTA_NO_ESPECIFICADO,
            motivo=resultado["motivo"],
        )
    return bolsa_uteq_pb2.VacanteResponse(
        disponible=resultado["disponible"],
        oferta_id=oferta_id,
        titulo=oferta["titulo"],
        empresa_id="" if oferta["empresa_id"] is None else str(oferta["empresa_id"]),
        estado=bolsa_uteq_pb2.EstadoOferta.Value(oferta["estado"]),
        fecha_cierre=oferta["fecha_cierre"].isoformat(),
        motivo=resultado["motivo"],
    )


def crear_servidor(servicio, puerto: int, host: str = "[::]") -> tuple[grpc.Server, int]:
    """Registra OfertaService. Con puerto 0 el sistema elige uno libre (útil en pruebas)."""
    servidor = grpc.server(futures.ThreadPoolExecutor(max_workers=HILOS, thread_name_prefix="grpc"))
    bolsa_uteq_pb2_grpc.add_OfertaServiceServicer_to_server(OfertaServicer(servicio), servidor)
    puerto_real = servidor.add_insecure_port(f"{host}:{puerto}")
    return servidor, puerto_real
