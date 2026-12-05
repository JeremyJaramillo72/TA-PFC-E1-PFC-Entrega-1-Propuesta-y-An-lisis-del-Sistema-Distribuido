"""Utilidades compartidas por las pruebas de servicio-ofertas (tokens, entorno y contrato)."""
import json
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

import jwt
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jsonschema import Draft202012Validator
from openapi_schema_validator import OAS30Validator, oas30_format_checker

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

ISSUER = "https://identidad.prueba"
AUDIENCE = "bolsa-uteq-api"
# Identificadores ficticios de cuentas de prueba.
EMPRESA_A = uuid.UUID("b0d4e6f8-2a3c-4e5f-9a7b-1c2d3e4f5a06")
EMPRESA_B = uuid.UUID("c1e5f7a9-3b4d-4f6a-8b8c-2d3e4f5a6b07")
GRADUADO = uuid.UUID("7c1f0a52-6f0b-4f0e-9b57-2a4f5d1c8e01")
ADMIN = uuid.UUID("9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c09")

with open(os.path.join(ROOT_DIR, "api", "openapi.yaml"), encoding="utf-8") as _archivo:
    ESQUEMAS_API = yaml.safe_load(_archivo)["components"]["schemas"]


def entorno(ruta_publica: str, **cambios) -> dict:
    base = {
        "APP_ENV": "development",
        "OFERTAS_DB_HOST": "localhost",
        "OFERTAS_DB_NAME": "bd_ofertas_test",
        "OFERTAS_DB_USER": "usr_test",
        "OFERTAS_DB_PASSWORD": "clave-ficticia",
        "JWT_ISSUER": ISSUER,
        "JWT_AUDIENCE": AUDIENCE,
        "JWT_PUBLIC_KEY_PATH": ruta_publica,
        "RABBITMQ_HOST": "localhost",
        "RABBITMQ_DEFAULT_USER": "usr_amqp_test",
        "RABBITMQ_DEFAULT_PASS": "clave-ficticia",
    }
    base.update(cambios)
    return base


class Firmante:
    """Emite JWT como lo haría servicio-identidad, con una clave RSA generada para la prueba."""

    def __init__(self, carpeta: str):
        self.privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.ruta_publica = os.path.join(carpeta, "jwt_public.pem")
        with open(self.ruta_publica, "wb") as archivo:
            archivo.write(self.privada.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            ))

    def token(self, usuario_id, rol: str, **cambios) -> str:
        ahora = datetime.now(timezone.utc)
        datos = {"sub": str(usuario_id), "iss": ISSUER, "aud": AUDIENCE, "role": rol,
                 "iat": ahora, "exp": ahora + timedelta(minutes=15), "jti": str(uuid.uuid4())}
        datos.update(cambios)
        return jwt.encode({k: v for k, v in datos.items() if v is not None}, self.privada, "RS256")

    def cabecera(self, usuario_id, rol: str) -> dict:
        return {"Authorization": f"Bearer {self.token(usuario_id, rol)}"}


def oferta_valida(**cambios) -> dict:
    datos = {
        "titulo": "Desarrollador Backend Junior",
        "descripcion": "Desarrollo de APIs REST en Python.",
        "carrera": "Ingeniería en Software",
        "requisitos": ["Python", "SQL"],
        "ubicacion": "Quevedo",
        "modalidad": "HIBRIDO",
        "fechaCierre": (date.today() + timedelta(days=30)).isoformat(),
    }
    datos.update(cambios)
    return datos


def errores_contrato(cuerpo, esquema: str) -> list:
    # La raíz incluye components para que se resuelvan los $ref (Modalidad, EstadoOferta...).
    raiz = {"$ref": f"#/components/schemas/{esquema}", "components": {"schemas": ESQUEMAS_API}}
    validador = OAS30Validator(raiz, format_checker=oas30_format_checker)
    return [e.message for e in validador.iter_errors(cuerpo)]


def errores_evento(evento: dict, archivo: str) -> list:
    with open(os.path.join(ROOT_DIR, "docs", "eventos", archivo), encoding="utf-8") as f:
        esquema = json.load(f)
    validador = Draft202012Validator(esquema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    return [e.message for e in validador.iter_errors(evento)]
