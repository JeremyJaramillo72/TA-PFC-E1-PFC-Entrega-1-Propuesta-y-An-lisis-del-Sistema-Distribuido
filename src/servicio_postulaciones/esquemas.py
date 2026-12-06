"""Cuerpos de solicitud y conversión de respuestas, iguales a los de api/openapi.yaml."""
import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EstadoPostulacion = Literal["ENVIADA", "EN_REVISION", "SELECCIONADA", "CERRADA"]

# Transiciones que puede pedir la empresa dueña de la oferta (RF-06).
TRANSICIONES = {
    "ENVIADA": {"EN_REVISION", "CERRADA"},
    "EN_REVISION": {"SELECCIONADA", "CERRADA"},
    "SELECCIONADA": set(),
    "CERRADA": set(),
}


class Solicitud(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class PostulacionRequest(Solicitud):
    # strict=False solo aquí: JSON no tiene tipo UUID y llega como texto.
    ofertaId: uuid.UUID = Field(strict=False)


class CambioEstadoRequest(Solicitud):
    estado: Literal["EN_REVISION", "SELECCIONADA", "CERRADA"]


def fecha_hora(valor: datetime) -> str:
    return valor.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def a_postulacion(fila: dict, historial: list) -> dict:
    return {
        "id": str(fila["id"]),
        "graduadoId": str(fila["graduado_id"]),
        "ofertaId": str(fila["oferta_id"]),
        "estado": fila["estado"],
        "historial": [
            {"estado": h["estado"], "cambiadoEn": fecha_hora(h["cambiado_en"])} for h in historial
        ],
        "creadaEn": fecha_hora(fila["creada_en"]),
    }
