"""Cuerpos de solicitud y conversión de respuestas, iguales a los de api/openapi.yaml."""
from datetime import date, datetime, timezone
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

Modalidad = Literal["PRESENCIAL", "REMOTO", "HIBRIDO"]
OrigenOferta = Literal["INTERNA", "EXTERNA"]
EstadoOferta = Literal["PENDIENTE_VALIDACION", "APROBADA", "RECHAZADA", "CERRADA"]

Requisito = Annotated[str, Field(min_length=1, max_length=200)]


class Solicitud(BaseModel):
    # strip evita que "     " cuente como un título de 5 caracteres.
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, hide_input_in_errors=True
    )


class OfertaRequest(Solicitud):
    titulo: str = Field(min_length=5, max_length=120)
    descripcion: str = Field(min_length=10, max_length=4000)
    carrera: str = Field(min_length=1, max_length=100)
    requisitos: list[Requisito] = Field(min_length=1, max_length=30)
    ubicacion: str = Field(min_length=1, max_length=100)
    modalidad: Modalidad
    # strict=False solo aquí: JSON no tiene tipo fecha y llega como texto AAAA-MM-DD.
    fechaCierre: date = Field(strict=False)


class Aprobacion(Solicitud):
    decision: Literal["APROBADA"]
    motivo: str = Field(default=None, max_length=500)


class Rechazo(Solicitud):
    decision: Literal["RECHAZADA"]
    motivo: str = Field(min_length=5, max_length=500)


RevisionRequest = Annotated[Union[Aprobacion, Rechazo], Field(discriminator="decision")]


def fecha_hora(valor: datetime) -> str:
    return valor.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def texto(valor):
    return None if valor is None else str(valor)


def a_oferta(fila: dict) -> dict:
    """Convierte una fila de la tabla ofertas al esquema Oferta del contrato."""
    return {
        "id": str(fila["id"]),
        "empresaId": texto(fila["empresa_id"]),
        "titulo": fila["titulo"],
        "descripcion": fila["descripcion"],
        "carrera": fila["carrera"],
        "requisitos": list(fila["requisitos"]),
        "ubicacion": fila["ubicacion"],
        "modalidad": fila["modalidad"],
        "origen": fila["origen"],
        "estado": fila["estado"],
        "fechaCierre": fila["fecha_cierre"].isoformat(),
        "fuente": fila["fuente"],
        "enlaceOriginal": fila["enlace_original"],
        "creadaEn": fecha_hora(fila["creada_en"]),
        "actualizadaEn": fecha_hora(fila["actualizada_en"]),
    }


def a_revision(fila: dict) -> dict:
    return {
        "id": str(fila["id"]),
        "ofertaId": str(fila["oferta_id"]),
        "decision": fila["decision"],
        "motivo": fila["motivo"],
        "revisadaPor": str(fila["revisada_por"]),
        "revisadaEn": fecha_hora(fila["revisada_en"]),
    }
