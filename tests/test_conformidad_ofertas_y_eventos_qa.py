"""Suite QA de conformidad contractual para servicio-ofertas y eventos AMQP (Issue #7).

Verifica de forma determinista y sin dependencias de red/BD:
1. Conformidad Pydantic (``OfertaRequest``, ``RevisionRequest``, ``a_oferta``, ``a_revision``)
   frente a ``api/openapi.yaml``.
2. Conformidad en vivo de ``servicio_ofertas.errores`` (400, 401, 403, 404, 405, 409, 500, 503)
   con ``FastAPI TestClient`` contra ``ErrorResponse`` y ``Retry-After: 30``.
3. Conformidad de constructores Outbox (``oferta_aprobada``, ``oferta_cerrada``) frente a
   ``docs/eventos/oferta_aprobada.schema.json`` y ``oferta_cerrada.schema.json``.
4. Coherencia de ``src/servicio_ofertas/esquema.sql`` (tablas, ``CHECK``, Outbox parcial).
"""

from __future__ import annotations

import importlib.util
import json
import sys
import types
import unittest
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import yaml
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from pydantic import TypeAdapter, ValidationError

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

OPENAPI_PATH = ROOT_DIR / "api" / "openapi.yaml"
EVENTOS_DIR = ROOT_DIR / "docs" / "eventos"
ESQUEMA_SQL_PATH = SRC_DIR / "servicio_ofertas" / "esquema.sql"


def _resolver_ref(spec: dict, nodo):
    while isinstance(nodo, dict) and "$ref" in nodo:
        destino = spec
        for parte in nodo["$ref"].removeprefix("#/").split("/"):
            destino = destino[parte]
        nodo = destino
    return nodo


def _expandir_esquema(spec: dict, nodo, visitados: frozenset[str] = frozenset()):
    if isinstance(nodo, dict) and "$ref" in nodo:
        ref = nodo["$ref"]
        if ref in visitados:
            return {}
        visitados = visitados | {ref}
        nodo = _resolver_ref(spec, nodo)
    if isinstance(nodo, dict):
        return {k: _expandir_esquema(spec, v, visitados) for k, v in nodo.items()}
    if isinstance(nodo, list):
        return [_expandir_esquema(spec, v, visitados) for v in nodo]
    return nodo


class TestConformidadOfertasYEventosQA(unittest.TestCase):
    """Pruebas QA de conformidad para servicio-ofertas, ErrorResponse y eventos Outbox."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))

    def _validador_openapi(self, nombre_esquema: str) -> OAS30Validator:
        esquema = _expandir_esquema(self.spec, self.spec["components"]["schemas"][nombre_esquema])
        return OAS30Validator(esquema, format_checker=oas30_format_checker)

    def _instalar_stubs_bd_y_amqp(self):
        """Instala stubs temporales solo si psycopg/psycopg_pool/pika faltan en el entorno."""
        previos: dict[str, object | None] = {}

        def _stub_si_falta(nombre: str, attrs: dict) -> None:
            previos[nombre] = sys.modules.get(nombre)
            raiz = nombre.split(".")[0]
            en_sys = sys.modules.get(raiz)
            if en_sys is None:
                if importlib.util.find_spec(raiz) is not None:
                    return
            elif getattr(en_sys, "__spec__", None) is not None:
                return
            sys.modules[nombre] = types.SimpleNamespace(__spec__=None, **attrs)

        op_err = type("OperationalError", (Exception,), {})
        db_err = type("Error", (Exception,), {})
        _stub_si_falta("psycopg", {"OperationalError": op_err, "Error": db_err, "__path__": []})
        _stub_si_falta("psycopg.rows", {"dict_row": object})
        _stub_si_falta("psycopg.types", {"__path__": []})
        _stub_si_falta("psycopg.types.json", {"Jsonb": dict})
        _stub_si_falta(
            "psycopg_pool",
            {
                "PoolTimeout": type("PoolTimeout", (Exception,), {}),
                "ConnectionPool": object,
            },
        )
        _stub_si_falta(
            "pika",
            {
                "BlockingConnection": object,
                "ConnectionParameters": object,
                "PlainCredentials": object,
            },
        )

        def _restaurar() -> None:
            for mod in ("servicio_ofertas.errores", "servicio_ofertas.eventos", "servicio_ofertas.base_datos"):
                sys.modules.pop(mod, None)
            for nombre, anterior in previos.items():
                if anterior is None:
                    sys.modules.pop(nombre, None)
                else:
                    sys.modules[nombre] = anterior  # type: ignore[assignment]

        self.addCleanup(_restaurar)
        return sys.modules["psycopg"].OperationalError  # type: ignore[attr-defined]

    def test_conformidad_pydantic_ofertas_y_revisiones_con_openapi(self) -> None:
        """Los modelos Pydantic y serializadores de servicio-ofertas cumplen api/openapi.yaml."""
        from servicio_ofertas.esquemas import (
            Aprobacion,
            OfertaRequest,
            Rechazo,
            RevisionRequest,
            a_oferta,
            a_revision,
        )

        v_oferta_req = self._validador_openapi("OfertaRequest")
        v_rev_req = self._validador_openapi("RevisionRequest")
        v_oferta = self._validador_openapi("Oferta")
        v_revision = self._validador_openapi("Revision")

        oferta_ok = OfertaRequest(
            titulo="Desarrollador Backend Python",
            descripcion="Desarrollo de microservicios distribuidos con FastAPI y PostgreSQL.",
            carrera="Ingeniería en Software",
            requisitos=["Python 3.12", "PostgreSQL", "Docker"],
            ubicacion="Quevedo",
            modalidad="HIBRIDO",
            fechaCierre=date(2027, 2, 15),
        ).model_dump(mode="json")
        self.assertEqual([e.message for e in v_oferta_req.iter_errors(oferta_ok)], [])

        adaptador_rev = TypeAdapter(RevisionRequest)
        aprob_ok = adaptador_rev.validate_python({"decision": "APROBADA"}).model_dump(exclude_none=True)
        rechazo_ok = adaptador_rev.validate_python(
            {"decision": "RECHAZADA", "motivo": "RUC de empresa pendiente de verificación."}
        ).model_dump()
        self.assertIsInstance(adaptador_rev.validate_python(aprob_ok), Aprobacion)
        self.assertIsInstance(adaptador_rev.validate_python(rechazo_ok), Rechazo)
        self.assertEqual([e.message for e in v_rev_req.iter_errors(aprob_ok)], [])
        self.assertEqual([e.message for e in v_rev_req.iter_errors(rechazo_ok)], [])

        ahora = datetime(2026, 12, 5, 15, 0, 0, tzinfo=timezone.utc)
        fila_oferta = {
            "id": uuid.UUID("3f2a9c10-1b7e-4c55-8f0d-6a1e2b3c4d05"),
            "empresa_id": uuid.UUID("b0d4e6f8-2a3c-4e5f-9a7b-1c2d3e4f5a06"),
            "titulo": "Desarrollador Backend Python",
            "descripcion": "Desarrollo de microservicios distribuidos con FastAPI y PostgreSQL.",
            "carrera": "Ingeniería en Software",
            "requisitos": ["Python 3.12", "PostgreSQL"],
            "ubicacion": "Quevedo",
            "modalidad": "HIBRIDO",
            "origen": "INTERNA",
            "estado": "APROBADA",
            "fecha_cierre": date(2027, 2, 15),
            "fuente": None,
            "enlace_original": None,
            "creada_en": ahora,
            "actualizada_en": ahora,
        }
        oferta_serializada = a_oferta(fila_oferta)
        self.assertEqual([e.message for e in v_oferta.iter_errors(oferta_serializada)], [])

        fila_revision = {
            "id": uuid.UUID("7c8d9e0f-1a2b-4c3d-9e4f-5a6b7c8d9e01"),
            "oferta_id": fila_oferta["id"],
            "decision": "APROBADA",
            "motivo": None,
            "revisada_por": uuid.UUID("9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c09"),
            "revisada_en": ahora,
        }
        rev_serializada = a_revision(fila_revision)
        self.assertEqual([e.message for e in v_revision.iter_errors(rev_serializada)], [])

        # Payloads inválidos rechazados tanto por Pydantic como por OpenAPI
        invalidos_oferta = [
            {
                "titulo": "Dev",
                "descripcion": "Descripción válida para prueba de oferta.",
                "carrera": "Software",
                "requisitos": ["Python"],
                "ubicacion": "Quevedo",
                "modalidad": "REMOTO",
                "fechaCierre": "2027-02-15",
            },
            {
                "titulo": "Desarrollador Junior",
                "descripcion": "Descripción válida para prueba de oferta.",
                "carrera": "Software",
                "requisitos": [],
                "ubicacion": "Quevedo",
                "modalidad": "REMOTO",
                "fechaCierre": "2027-02-15",
            },
            {
                "titulo": "Desarrollador Junior",
                "descripcion": "Descripción válida para prueba de oferta.",
                "carrera": "Software",
                "requisitos": ["Python"],
                "ubicacion": "Quevedo",
                "modalidad": "OTRA",
                "fechaCierre": "2027-02-15",
            },
            {
                "titulo": "Desarrollador Junior",
                "descripcion": "Descripción válida para prueba de oferta.",
                "carrera": "Software",
                "requisitos": ["Python"],
                "ubicacion": "Quevedo",
                "modalidad": "REMOTO",
                "fechaCierre": "2027-02-15",
                "campoExtra": True,
            },
        ]
        for payload in invalidos_oferta:
            with self.subTest(payload=payload):
                self.assertFalse(v_oferta_req.is_valid(payload))
                with self.assertRaises(ValidationError):
                    OfertaRequest.model_validate(payload)

        # Rechazo de solo espacios tras str_strip_whitespace=True
        with self.assertRaises(ValidationError):
            OfertaRequest.model_validate({**oferta_ok, "titulo": "     "})

        for rev_invalida in (
            {"decision": "RECHAZADA"},
            {"decision": "RECHAZADA", "motivo": "no"},
            {"decision": "INVALIDA"},
        ):
            with self.subTest(rev_invalida=rev_invalida):
                self.assertFalse(v_rev_req.is_valid(rev_invalida))
                with self.assertRaises(ValidationError):
                    adaptador_rev.validate_python(rev_invalida)

    def test_conformidad_error_response_vivo_servicio_ofertas(self) -> None:
        """Todas las respuestas HTTP de error de servicio-ofertas cumplen ErrorResponse."""
        op_err_cls = self._instalar_stubs_bd_y_amqp()
        sys.modules.pop("servicio_ofertas.errores", None)
        from servicio_ofertas.errores import (
            AccesoDenegado,
            Conflicto,
            DependenciaNoDisponible,
            NoAutenticado,
            NoEncontrado,
            SolicitudInvalida,
            registrar_manejadores,
            respuesta_error,
        )
        from servicio_ofertas.esquemas import OfertaRequest

        app = FastAPI()
        registrar_manejadores(app)

        @app.middleware("http")
        async def correlacion(request: Request, call_next):
            cid = request.headers.get("X-Correlation-ID")
            try:
                request.state.correlation_id = str(uuid.UUID(cid)) if cid else str(uuid.uuid4())
            except ValueError:
                request.state.correlation_id = str(uuid.uuid4())
            resp = await call_next(request)
            resp.headers["X-Correlation-ID"] = request.state.correlation_id
            return resp

        @app.post("/api/v1/ofertas")
        def crear_oferta(datos: OfertaRequest):
            return {"titulo": datos.titulo}

        @app.get("/qa/400")
        def e400():
            raise SolicitudInvalida([{"campo": "fechaCierre", "mensaje": "Debe ser futura."}])

        @app.get("/qa/401")
        def e401():
            raise NoAutenticado()

        @app.get("/qa/403")
        def e403():
            raise AccesoDenegado()

        @app.get("/qa/404")
        def e404():
            raise NoEncontrado()

        @app.get("/qa/409")
        def e409():
            raise Conflicto()

        @app.get("/qa/500")
        def e500(request: Request):
            return respuesta_error(request, 500)

        @app.get("/qa/503-dep")
        def e503_dep():
            raise DependenciaNoDisponible()

        @app.get("/qa/503-bd")
        def e503_bd():
            raise op_err_cls("bd_ofertas fuera de línea")

        cliente = TestClient(app)
        v_error = self._validador_openapi("ErrorResponse")
        cid = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"
        valor_sensible = "ValorNoDebeFiltrarse123"

        casos = [
            (
                400,
                cliente.post(
                    "/api/v1/ofertas",
                    json={"titulo": valor_sensible[:3], "requisitos": []},
                    headers={"X-Correlation-ID": cid},
                ),
            ),
            (400, cliente.get("/qa/400", headers={"X-Correlation-ID": cid})),
            (401, cliente.get("/qa/401", headers={"X-Correlation-ID": cid})),
            (403, cliente.get("/qa/403", headers={"X-Correlation-ID": cid})),
            (404, cliente.get("/qa/404", headers={"X-Correlation-ID": cid})),
            (405, cliente.get("/api/v1/ofertas", headers={"X-Correlation-ID": cid})),
            (409, cliente.get("/qa/409", headers={"X-Correlation-ID": cid})),
            (500, cliente.get("/qa/500", headers={"X-Correlation-ID": cid})),
            (503, cliente.get("/qa/503-dep", headers={"X-Correlation-ID": cid})),
            (503, cliente.get("/qa/503-bd", headers={"X-Correlation-ID": cid})),
        ]

        for status_esp, resp in casos:
            with self.subTest(status=status_esp, path=resp.request.url.path):
                self.assertEqual(resp.status_code, status_esp)
                cuerpo = resp.json()
                errores = [e.message for e in v_error.iter_errors(cuerpo)]
                self.assertEqual(errores, [], f"ErrorResponse inválido: {errores}")
                self.assertEqual(resp.headers["X-Correlation-ID"], cid)
                self.assertEqual(cuerpo["correlationId"], cid)
                self.assertNotIn(valor_sensible[:3], resp.text) if status_esp == 400 else None
                if status_esp == 503:
                    self.assertEqual(resp.headers.get("Retry-After"), "30")

    def test_conformidad_eventos_amqp_oferta_aprobada_y_cerrada_con_json_schema(self) -> None:
        """Los constructores Outbox reales generan sobres válidos según docs/eventos/*.schema.json."""
        self._instalar_stubs_bd_y_amqp()
        sys.modules.pop("servicio_ofertas.eventos", None)
        from servicio_ofertas.eventos import oferta_aprobada, oferta_cerrada

        ahora = datetime(2026, 12, 5, 15, 30, 0, tzinfo=timezone.utc)
        cid = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"
        oferta = {
            "id": uuid.UUID("3f2a9c10-1b7e-4c55-8f0d-6a1e2b3c4d05"),
            "empresa_id": uuid.UUID("b0d4e6f8-2a3c-4e5f-9a7b-1c2d3e4f5a06"),
            "titulo": "Desarrollador Backend Python",
            "carrera": "Ingeniería en Software",
            "ubicacion": "Quevedo",
            "modalidad": "HIBRIDO",
            "origen": "INTERNA",
            "fecha_cierre": date(2027, 2, 15),
            "actualizada_en": ahora,
        }
        revision = {
            "revisada_por": uuid.UUID("9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c09"),
            "revisada_en": ahora,
        }

        ev_aprobada = oferta_aprobada(oferta, revision, cid)
        ev_cerrada = oferta_cerrada(
            oferta,
            oferta["empresa_id"],
            "EMPRESA",
            "CIERRE_MANUAL",
            cid,
        )

        for archivo_schema, evento in (
            ("oferta_aprobada.schema.json", ev_aprobada),
            ("oferta_cerrada.schema.json", ev_cerrada),
        ):
            with self.subTest(schema=archivo_schema):
                schema = json.loads((EVENTOS_DIR / archivo_schema).read_text(encoding="utf-8"))
                validador = Draft202012Validator(schema, format_checker=FormatChecker())
                errores = [e.message for e in validador.iter_errors(evento)]
                self.assertEqual(errores, [], f"{archivo_schema} rechazó evento: {errores}")
                self.assertEqual(evento["producer"], "servicio-ofertas")
                self.assertEqual(evento["version"], "1.0")
                uuid.UUID(evento["eventId"])

    def test_coherencia_esquema_sql_outbox_e_indices_servicio_ofertas(self) -> None:
        """El esquema DDL de bd_ofertas respeta estados OpenAPI y patrón Outbox."""
        sql = ESQUEMA_SQL_PATH.read_text(encoding="utf-8")
        for requerido in (
            "CREATE TABLE IF NOT EXISTS ofertas",
            "CREATE TABLE IF NOT EXISTS revisiones",
            "CREATE TABLE IF NOT EXISTS outbox_eventos",
            "'PENDIENTE_VALIDACION', 'APROBADA', 'RECHAZADA', 'CERRADA'",
            "'PRESENCIAL', 'REMOTO', 'HIBRIDO'",
            "'INTERNA', 'EXTERNA'",
            "CONSTRAINT ck_ofertas_origen",
            "CONSTRAINT ck_revisiones_motivo",
            "WHERE publicado_en IS NULL",
        ):
            self.assertIn(requerido, sql)


if __name__ == "__main__":
    unittest.main()
