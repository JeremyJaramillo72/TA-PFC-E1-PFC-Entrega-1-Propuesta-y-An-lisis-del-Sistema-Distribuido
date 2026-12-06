"""Validación del JWT RS256 emitido por servicio-identidad (ADR-006).

Kong ya valida el token, pero el servicio lo vuelve a comprobar: así una llamada que llegue
directamente a la red interna tampoco se acepta sin credenciales.
"""
import threading
import uuid
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from fastapi import Request

from .config import Configuracion
from .errores import AccesoDenegado, DependenciaNoDisponible, NoAutenticado

ALGORITMO = "RS256"
ROLES = ("GRADUADO", "EMPRESA", "ADMIN")


@dataclass(frozen=True)
class Usuario:
    id: uuid.UUID
    rol: str
    # Claim "email" del access token; se cruza con el padrón institucional.
    correo: str | None = None


class ClavePublica:
    """Lee la clave pública compartida por servicio-identidad la primera vez que se necesita."""

    def __init__(self, ruta: str):
        self.ruta = ruta
        self._clave = None
        self._candado = threading.Lock()

    def obtener(self):
        if self._clave is None:
            with self._candado:
                if self._clave is None:
                    try:
                        with open(self.ruta, "rb") as archivo:
                            self._clave = load_pem_public_key(archivo.read())
                    except (OSError, ValueError):
                        # Identidad aún no publicó la clave: es temporal, no culpa del cliente.
                        raise DependenciaNoDisponible() from None
        return self._clave


def verificar_token(config: Configuracion, clave_publica, token: str) -> Usuario:
    try:
        datos = jwt.decode(
            token,
            clave_publica,
            algorithms=[ALGORITMO],
            issuer=config.jwt_issuer,
            audience=config.jwt_audience,
            options={"require": ["sub", "iss", "aud", "role", "exp"]},
        )
        correo = datos.get("email")
        usuario = Usuario(
            uuid.UUID(datos["sub"]), datos["role"], correo.lower() if isinstance(correo, str) else None
        )
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        raise NoAutenticado() from None
    if usuario.rol not in ROLES:
        raise NoAutenticado()
    return usuario


def dependencia_usuario(config: Configuracion, clave: ClavePublica):
    """Crea la dependencia de FastAPI que obtiene el usuario desde Authorization: Bearer."""

    def usuario_actual(request: Request) -> Usuario:
        cabecera = request.headers.get("Authorization", "")
        esquema, _, token = cabecera.partition(" ")
        if esquema.lower() != "bearer" or not token.strip():
            raise NoAutenticado()
        return verificar_token(config, clave.obtener(), token.strip())

    return usuario_actual


def exigir_rol(usuario: Usuario, *roles: str) -> None:
    if usuario.rol not in roles:
        raise AccesoDenegado()
