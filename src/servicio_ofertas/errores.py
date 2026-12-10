"""Formato único ErrorResponse de api/openapi.yaml."""
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from psycopg_pool import PoolClosed, PoolTimeout
from starlette.exceptions import HTTPException

logger = logging.getLogger("servicio_ofertas")

ERRORES = {
    400: ("SOLICITUD_INVALIDA", "La solicitud contiene campos inválidos."),
    401: ("NO_AUTENTICADO", "Credenciales o token no válidos."),
    403: ("ACCESO_DENEGADO", "No tiene permiso para realizar esta operación."),
    404: ("RECURSO_NO_ENCONTRADO", "El recurso solicitado no existe."),
    405: ("METODO_NO_PERMITIDO", "El método HTTP no está permitido para este recurso."),
    409: ("CONFLICTO", "La operación no es posible en el estado actual del recurso."),
    500: ("ERROR_INTERNO", "Ocurrió un error inesperado."),
    503: ("SERVICIO_NO_DISPONIBLE", "El servicio no está disponible temporalmente."),
}


class ErrorDominio(Exception):
    """Error de negocio que se traduce directamente a un código HTTP."""

    status = 500

    def __init__(self, detalles=None):
        super().__init__()
        self.detalles = detalles or []


class SolicitudInvalida(ErrorDominio):
    status = 400


class NoAutenticado(ErrorDominio):
    status = 401


class AccesoDenegado(ErrorDominio):
    status = 403


class NoEncontrado(ErrorDominio):
    status = 404


class Conflicto(ErrorDominio):
    status = 409


class DependenciaNoDisponible(ErrorDominio):
    status = 503


def respuesta_error(request: Request, status: int, detalles=None, cabeceras=None) -> JSONResponse:
    codigo, mensaje = ERRORES.get(status, ("ERROR_HTTP", "No se pudo procesar la solicitud."))
    return JSONResponse(
        status_code=status,
        headers=cabeceras,
        content={
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "status": status,
            "codigo": codigo,
            "mensaje": mensaje,
            "path": request.url.path,
            "correlationId": request.state.correlation_id,
            "detalles": detalles or [],
        },
    )


# Etiquetas que Pydantic agrega a la ruta del error cuando valida RevisionRequest.
ETIQUETAS_UNION = {"APROBADA", "RECHAZADA"}


def _campo(error: dict) -> str:
    if error["type"].startswith("union_tag"):
        return "decision"
    # Se omite la sección (body, query, path) y la etiqueta de la unión.
    partes = [str(p) for p in error["loc"][1:] if p not in ETIQUETAS_UNION]
    return ".".join(partes) or "cuerpo"


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def solicitud_invalida(request, error):
        # Solo se informa el campo: nunca se devuelve el valor recibido.
        detalles = []
        for e in error.errors():
            detalle = {
                "campo": _campo(e),
                "mensaje": "El campo es obligatorio." if e["type"] == "missing" else "El valor no es válido.",
            }
            if detalle not in detalles:
                detalles.append(detalle)
        return respuesta_error(request, 400, detalles)

    @app.exception_handler(ErrorDominio)
    async def error_dominio(request, error):
        cabeceras = {"Retry-After": "30"} if error.status == 503 else None
        return respuesta_error(request, error.status, error.detalles, cabeceras)

    @app.exception_handler(HTTPException)
    async def error_http(request, error):
        return respuesta_error(request, error.status_code, cabeceras=error.headers)

    async def base_no_disponible(request, error):
        logger.error(
            "bd_ofertas no disponible (%s) correlation_id=%s",
            type(error).__name__,
            request.state.correlation_id,
        )
        return respuesta_error(request, 503, cabeceras={"Retry-After": "30"})

    app.add_exception_handler(OperationalError, base_no_disponible)
    app.add_exception_handler(PoolTimeout, base_no_disponible)
    app.add_exception_handler(PoolClosed, base_no_disponible)
