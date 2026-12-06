"""Servidor gRPC interno PerfilService (puerto 50051, ADR-004).

Solo lo consume servicio-postulaciones dentro de net_servicios; no se publica por Kong.
El campo cedula_o_id recibe el graduadoId (UUID, "sub" del JWT), nunca una cédula real.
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

logger = logging.getLogger("servicio_perfiles.grpc")
HILOS = 8


class PerfilServicer(bolsa_uteq_pb2_grpc.PerfilServiceServicer):
    def __init__(self, servicio):
        self.servicio = servicio

    def VerificarElegibilidad(self, request, context):
        try:
            graduado_id = uuid.UUID(request.cedula_o_id)
        except ValueError:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "cedula_o_id debe ser el UUID del graduado.")
        try:
            resultado = self.servicio.verificar_elegibilidad(graduado_id)
        except (ErrorBaseDatos, PoolTimeout):
            logger.error("bd_perfiles no disponible al verificar al graduado %s", graduado_id)
            context.abort(grpc.StatusCode.UNAVAILABLE, "bd_perfiles no disponible.")
        logger.info(
            "VerificarElegibilidad graduado=%s oferta=%s elegible=%s",
            graduado_id, request.codigo_oferta, resultado["elegible"],
        )
        return respuesta_elegibilidad(resultado)


def respuesta_elegibilidad(resultado: dict):
    perfil = resultado["perfil"] or {}
    return bolsa_uteq_pb2.ElegibilidadResponse(
        elegible=resultado["elegible"],
        nombre_completo=perfil.get("nombre_completo", ""),
        carrera=perfil.get("carrera", ""),
        motivo=resultado["motivo"],
    )


def crear_servidor(servicio, puerto: int, host: str = "[::]") -> tuple[grpc.Server, int]:
    """Registra PerfilService. Con puerto 0 el sistema elige uno libre (útil en pruebas)."""
    servidor = grpc.server(futures.ThreadPoolExecutor(max_workers=HILOS, thread_name_prefix="grpc"))
    bolsa_uteq_pb2_grpc.add_PerfilServiceServicer_to_server(PerfilServicer(servicio), servidor)
    puerto_real = servidor.add_insecure_port(f"{host}:{puerto}")
    return servidor, puerto_real
