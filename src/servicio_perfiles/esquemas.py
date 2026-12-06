"""Cuerpos de solicitud y conversión de respuestas, iguales a los de api/openapi.yaml."""
from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Habilidad = Annotated[str, Field(min_length=1, max_length=60)]


class PerfilRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, hide_input_in_errors=True
    )

    habilidades: list[Habilidad] = Field(max_length=50)
    disponible: bool


def fecha_hora(valor: datetime) -> str:
    return valor.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def a_perfil(fila: dict) -> dict:
    return {
        "graduadoId": str(fila["graduado_id"]),
        "nombreCompleto": fila["nombre_completo"],
        "carrera": fila["carrera"],
        "correo": fila["correo"],
        "habilidades": list(fila["habilidades"]),
        "disponible": fila["disponible"],
        "tieneCv": fila["tiene_cv"],
        "actualizadoEn": fecha_hora(fila["actualizado_en"]),
    }


def a_favorito(fila: dict) -> dict:
    return {"ofertaId": str(fila["oferta_id"]), "agregadoEn": fecha_hora(fila["agregado_en"])}
