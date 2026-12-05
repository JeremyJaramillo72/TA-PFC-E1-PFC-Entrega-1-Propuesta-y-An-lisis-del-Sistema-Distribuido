"""Suite QA avanzada de conformidad contractual, seguridad y borde API (Issue #36).

Verifica de forma determinista y sin dependencias externas:
1. Validación exhaustiva del 100 % de ejemplos de request y response en ``api/openapi.yaml``.
2. Matriz de seguridad Bearer/RBAC (4 rutas públicas, 20 protegidas) y cero esquemas huérfanos.
3. Conformidad real entre ``servicio-identidad`` (Pydantic + FastAPI ErrorResponse) y ``api/openapi.yaml``.
4. Conformidad del plugin Lua de Kong (``bolsa-error-formatter``) con ``ErrorResponse`` y ``Retry-After``.
5. Coherencia de paginación estándar y parámetros ``{*Id}`` con formato UUID en todas las rutas.
"""

from __future__ import annotations

import re
import sys
import types
import unittest
import uuid
from pathlib import Path

import yaml
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from pydantic import ValidationError

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

OPENAPI_PATH = ROOT_DIR / "api" / "openapi.yaml"
LUA_PLUGIN_PATH = ROOT_DIR / "gateway" / "plugins" / "bolsa-error-formatter" / "handler.lua"

METODOS_HTTP = {"get", "post", "put", "patch", "delete"}
OPERACIONES_PUBLICAS = {
    "registrarCuenta",
    "iniciarSesion",
    "renovarToken",
    "obtenerJwks",
}
ROLES_VALIDOS = {"GRADUADO", "EMPRESA", "ADMIN"}
OPERACIONES_PAGINADAS = {
    "listarFavoritos",
    "listarOfertas",
    "listarPostulaciones",
    "listarAuditoria",
}


def _resolver_ref(spec: dict, nodo):
    """Resuelve referencias ``$ref`` locales dentro de ``api/openapi.yaml``."""
    while isinstance(nodo, dict) and "$ref" in nodo:
        destino = spec
        for parte in nodo["$ref"].removeprefix("#/").split("/"):
            destino = destino[parte]
        nodo = destino
    return nodo


def _expandir_esquema(spec: dict, nodo, visitados: frozenset[str] = frozenset()):
    """Expande recursivamente un esquema OpenAPI resolviendo todos sus ``$ref``."""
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


class TestAuditoriaContratosYSeguridadQA(unittest.TestCase):
    """Pruebas QA de conformidad contractual, seguridad y borde (Issue #36)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
        cls.operaciones: dict[str, tuple[str, str, dict, dict]] = {}
        for ruta, item in cls.spec["paths"].items():
            for metodo, operacion in item.items():
                if metodo in METODOS_HTTP:
                    cls.operaciones[operacion["operationId"]] = (ruta, metodo, item, operacion)

    def _validador_esquema(self, nombre: str) -> OAS30Validator:
        esquema = _expandir_esquema(self.spec, self.spec["components"]["schemas"][nombre])
        return OAS30Validator(esquema, format_checker=oas30_format_checker)

    def _parametros_operacion(self, item: dict, operacion: dict) -> list[dict]:
        crudos = list(item.get("parameters", [])) + list(operacion.get("parameters", []))
        return [_resolver_ref(self.spec, p) for p in crudos]

    def test_validacion_exhaustiva_ejemplos_request_y_response(self) -> None:
        """Todos los ejemplos JSON de requestBody, responses y components.responses deben ser válidos."""
        total_ejemplos = 0

        def validar_contenido_json(origen: str, contenido: dict) -> None:
            nonlocal total_ejemplos
            media = contenido.get("application/json")
            if not media or "schema" not in media:
                return
            esquema = _expandir_esquema(self.spec, media["schema"])
            validador = OAS30Validator(esquema, format_checker=oas30_format_checker)

            if "example" in media:
                total_ejemplos += 1
                errores = [e.message for e in validador.iter_errors(media["example"])]
                self.assertEqual(errores, [], f"Ejemplo inválido en {origen}: {errores}")

            for nombre_ej, ej in media.get("examples", {}).items():
                ej_resuelto = _resolver_ref(self.spec, ej)
                if "value" in ej_resuelto:
                    total_ejemplos += 1
                    errores = [e.message for e in validador.iter_errors(ej_resuelto["value"])]
                    self.assertEqual(
                        errores,
                        [],
                        f"Ejemplo '{nombre_ej}' inválido en {origen}: {errores}",
                    )

        for op_id, (ruta, metodo, _, operacion) in self.operaciones.items():
            req_body = operacion.get("requestBody")
            if req_body:
                req_resuelto = _resolver_ref(self.spec, req_body)
                validar_contenido_json(
                    f"{metodo.upper()} {ruta} ({op_id}) requestBody",
                    req_resuelto.get("content", {}),
                )
            for codigo, resp in operacion.get("responses", {}).items():
                resp_resuelta = _resolver_ref(self.spec, resp)
                validar_contenido_json(
                    f"{metodo.upper()} {ruta} ({op_id}) response {codigo}",
                    resp_resuelta.get("content", {}),
                )

        for nombre_resp, resp in self.spec.get("components", {}).get("responses", {}).items():
            resp_resuelta = _resolver_ref(self.spec, resp)
            validar_contenido_json(
                f"components.responses.{nombre_resp}",
                resp_resuelta.get("content", {}),
            )

        self.assertGreaterEqual(total_ejemplos, 20)

    def test_matriz_seguridad_bearer_rbac_y_cero_esquemas_huerfanos(self) -> None:
        """Valida separación pública/protegida, roles x-roles y alcanzabilidad de esquemas."""
        seguridad_global = self.spec.get("security", [])
        self.assertIn({"BearerAuth": []}, seguridad_global)

        publicas_vistas = set()
        protegidas_vistas = set()

        for op_id, (ruta, metodo, _, operacion) in self.operaciones.items():
            seguridad = operacion.get("security", seguridad_global)
            if seguridad == []:
                publicas_vistas.add(op_id)
            else:
                protegidas_vistas.add(op_id)
                self.assertIn({"BearerAuth": []}, seguridad, f"{op_id} sin BearerAuth")
                roles = operacion.get("x-roles", [])
                self.assertTrue(roles, f"{metodo.upper()} {ruta} ({op_id}) sin x-roles")
                self.assertTrue(
                    set(roles) <= ROLES_VALIDOS,
                    f"{op_id} contiene roles no válidos: {roles}",
                )
                codigos_resp = set(operacion.get("responses", {}).keys())
                self.assertTrue(
                    {"401", "403", "429", "503", "default"} <= codigos_resp,
                    f"{op_id} omite respuestas estándar de seguridad/borde: {codigos_resp}",
                )

        self.assertEqual(publicas_vistas, OPERACIONES_PUBLICAS)
        self.assertEqual(len(protegidas_vistas), 20)

        # Verificar cero esquemas huérfanos en components.schemas
        referencias: set[str] = set()

        def recolectar_refs(nodo) -> None:
            if isinstance(nodo, dict):
                ref = nodo.get("$ref", "")
                if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                    referencias.add(ref.split("/")[-1])
                for v in nodo.values():
                    recolectar_refs(v)
            elif isinstance(nodo, list):
                for v in nodo:
                    recolectar_refs(v)

        recolectar_refs(self.spec["paths"])
        recolectar_refs(self.spec["components"]["responses"])
        cambio = True
        while cambio:
            antes = len(referencias)
            for nombre in list(referencias):
                recolectar_refs(self.spec["components"]["schemas"][nombre])
            cambio = len(referencias) > antes

        todos_los_esquemas = set(self.spec["components"]["schemas"].keys())
        self.assertEqual(todos_los_esquemas - referencias, set())

    def test_conformidad_contrato_servicio_identidad_pydantic_y_errores(self) -> None:
        """Los esquemas Pydantic y errores HTTP reales de servicio-identidad cumplen openapi.yaml."""
        from servicio_identidad.esquemas import LoginRequest, RefreshRequest, TokenResponse

        v_login = self._validador_esquema("LoginRequest")
        v_refresh = self._validador_esquema("RefreshRequest")
        v_token = self._validador_esquema("TokenResponse")
        v_error = self._validador_esquema("ErrorResponse")

        # Modelos válidos deben validar contra OpenAPI 3.0.3
        login_sin_totp = LoginRequest(
            correo="graduado@uteq.edu.ec", contrasena="Clave-Segura-2026"
        ).model_dump(exclude_defaults=True)
        login_con_totp = LoginRequest(
            correo="graduado@uteq.edu.ec", contrasena="Clave-Segura-2026", codigoTotp="123456"
        ).model_dump()
        self.assertEqual([e.message for e in v_login.iter_errors(login_sin_totp)], [])
        self.assertEqual([e.message for e in v_login.iter_errors(login_con_totp)], [])

        refresh_ok = RefreshRequest(refreshToken="rt_valido_demo_2026").model_dump()
        self.assertEqual([e.message for e in v_refresh.iter_errors(refresh_ok)], [])

        token_ok = TokenResponse(
            accessToken="eyJhbGciOiJSUzI1NiJ9.payload.sig",
            refreshToken="rt_nuevo_2026",
            expiresIn=900,
        ).model_dump()
        self.assertEqual([e.message for e in v_token.iter_errors(token_ok)], [])

        # Payloads inválidos deben fallar tanto en Pydantic como en OpenAPI
        secreto_prueba = "SecretoSuperConfidencial99"
        invalidos_login = [
            {"correo": "invalido", "contrasena": secreto_prueba},
            {"correo": "graduado@uteq.edu.ec", "contrasena": secreto_prueba, "rol": "ADMIN"},
            {"correo": "graduado@uteq.edu.ec", "contrasena": secreto_prueba, "codigoTotp": "123"},
        ]
        for payload in invalidos_login:
            with self.subTest(payload=payload):
                self.assertFalse(v_login.is_valid(payload))
                with self.assertRaises(ValidationError) as ctx:
                    LoginRequest.model_validate(payload)
                self.assertNotIn(secreto_prueba, str(ctx.exception))

        # Preparar stub temporal de psycopg si no está instalado en el entorno local
        psycopg_original = sys.modules.get("psycopg")
        try:
            import psycopg  # type: ignore  # noqa: F401
        except ImportError:
            op_err_cls = type("OperationalError", (Exception,), {})
            sys.modules["psycopg"] = types.SimpleNamespace(OperationalError=op_err_cls)
        else:
            op_err_cls = sys.modules["psycopg"].OperationalError

        def restaurar_psycopg() -> None:
            sys.modules.pop("servicio_identidad.errores", None)
            if psycopg_original is None:
                sys.modules.pop("psycopg", None)
            else:
                sys.modules["psycopg"] = psycopg_original

        self.addCleanup(restaurar_psycopg)
        sys.modules.pop("servicio_identidad.errores", None)
        from servicio_identidad.errores import NoAutenticado, registrar_manejadores, respuesta_error

        app = FastAPI()
        registrar_manejadores(app)

        @app.middleware("http")
        async def correlacion_middleware(request: Request, call_next):
            cid = request.headers.get("X-Correlation-ID")
            try:
                request.state.correlation_id = str(uuid.UUID(cid)) if cid else str(uuid.uuid4())
            except ValueError:
                request.state.correlation_id = str(uuid.uuid4())
            resp = await call_next(request)
            resp.headers["X-Correlation-ID"] = request.state.correlation_id
            return resp

        @app.post("/api/v1/auth/login")
        def login_simulado(datos: LoginRequest):
            return {"ok": True, "correo": datos.correo}

        @app.get("/qa/401")
        def error_401():
            raise NoAutenticado()

        @app.get("/qa/500")
        def error_500(request: Request):
            return respuesta_error(request, 500)

        @app.get("/qa/503")
        def error_503():
            raise op_err_cls("bd_identidad fuera de línea")

        cliente = TestClient(app)
        cid_propio = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"

        respuestas_error = [
            (
                400,
                cliente.post(
                    "/api/v1/auth/login",
                    json={"correo": "mal", "contrasena": secreto_prueba},
                    headers={"X-Correlation-ID": cid_propio},
                ),
            ),
            (401, cliente.get("/qa/401", headers={"X-Correlation-ID": cid_propio})),
            (404, cliente.get("/ruta-inexistente", headers={"X-Correlation-ID": cid_propio})),
            (405, cliente.get("/api/v1/auth/login", headers={"X-Correlation-ID": cid_propio})),
            (500, cliente.get("/qa/500", headers={"X-Correlation-ID": cid_propio})),
            (503, cliente.get("/qa/503", headers={"X-Correlation-ID": cid_propio})),
        ]

        for status_esperado, resp in respuestas_error:
            with self.subTest(status=status_esperado):
                self.assertEqual(resp.status_code, status_esperado)
                cuerpo = resp.json()
                errores_esquema = [e.message for e in v_error.iter_errors(cuerpo)]
                self.assertEqual(errores_esquema, [], f"ErrorResponse inválido: {errores_esquema}")
                self.assertEqual(resp.headers["X-Correlation-ID"], cid_propio)
                self.assertEqual(cuerpo["correlationId"], cid_propio)
                self.assertNotIn(secreto_prueba, resp.text)
                if status_esperado == 503:
                    self.assertEqual(resp.headers.get("Retry-After"), "30")

    def test_conformidad_plugin_lua_kong_con_error_response_openapi(self) -> None:
        """El catálogo ERROR_CATALOG del plugin Lua de Kong debe cumplir ErrorResponse."""
        lua = LUA_PLUGIN_PATH.read_text(encoding="utf-8")
        self.assertIn('if source == "service" then', lua)

        for campo in ("timestamp", "status", "codigo", "mensaje", "path", "correlationId", "detalles"):
            self.assertIn(f"{campo} =", lua, f"Falta campo {campo} en body_filter del plugin Lua")

        bloques = re.findall(
            r"\[(\d{3})\]\s*=\s*\{(.*?)\n\s*\}",
            lua,
            flags=re.DOTALL,
        )
        catalogo: dict[int, tuple[str, str, bool]] = {}
        for status_str, cuerpo in bloques:
            m_cod = re.search(r'codigo\s*=\s*"([^"]+)"', cuerpo)
            m_msg = re.search(r'mensaje\s*=\s*"([^"]+)"', cuerpo)
            self.assertIsNotNone(m_cod, status_str)
            self.assertIsNotNone(m_msg, status_str)
            retry_after = "retry_after = true" in cuerpo
            catalogo[int(status_str)] = (m_cod.group(1), m_msg.group(1), retry_after)

        self.assertEqual(set(catalogo), {401, 403, 404, 429, 502, 503, 504})
        for codigo_http in (429, 502, 503):
            self.assertTrue(catalogo[codigo_http][2], f"Falta retry_after = true para HTTP {codigo_http}")

        v_error = self._validador_esquema("ErrorResponse")
        for status_http, (codigo, mensaje, _) in catalogo.items():
            self.assertRegex(codigo, r"^[A-Z_]+$")
            self.assertTrue(mensaje.strip())
            simulado = {
                "timestamp": "2026-12-04T20:00:00Z",
                "status": status_http,
                "codigo": codigo,
                "mensaje": mensaje,
                "path": "/api/v1/ofertas",
                "correlationId": "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11",
                "detalles": [],
            }
            errores = [e.message for e in v_error.iter_errors(simulado)]
            self.assertEqual(errores, [], f"Payload Kong HTTP {status_http} inválido: {errores}")

    def test_paginacion_y_formatos_uuid_en_parametros_de_ruta(self) -> None:
        """Las rutas paginadas y parámetros {*Id} deben respetar las convenciones del contrato."""
        for op_id in OPERACIONES_PAGINADAS:
            with self.subTest(operacion=op_id):
                _, _, item, operacion = self.operaciones[op_id]
                params = {p["name"]: p for p in self._parametros_operacion(item, operacion)}
                self.assertIn("page", params)
                self.assertIn("size", params)
                self.assertEqual(params["page"]["schema"].get("minimum"), 1)
                self.assertEqual(params["size"]["schema"].get("minimum"), 1)
                self.assertEqual(params["size"]["schema"].get("maximum"), 100)

                resp_200 = _resolver_ref(self.spec, operacion["responses"]["200"])
                esquema_200 = _resolver_ref(self.spec, resp_200["content"]["application/json"]["schema"])
                self.assertIn("contenido", esquema_200["properties"])
                self.assertIn("pagina", esquema_200["properties"])
                self.assertEqual(
                    esquema_200["properties"]["pagina"].get("$ref"),
                    "#/components/schemas/Pagina",
                )

        for ruta, item in self.spec["paths"].items():
            parametros_ruta = re.findall(r"\{([^}]+)\}", ruta)
            if not parametros_ruta:
                continue
            for metodo, operacion in item.items():
                if metodo not in METODOS_HTTP:
                    continue
                params = {p["name"]: p for p in self._parametros_operacion(item, operacion)}
                for nombre_param in parametros_ruta:
                    with self.subTest(ruta=ruta, metodo=metodo, param=nombre_param):
                        self.assertIn(nombre_param, params)
                        self.assertEqual(params[nombre_param]["in"], "path")
                        self.assertIs(params[nombre_param]["required"], True)
                        self.assertEqual(params[nombre_param]["schema"]["type"], "string")
                        self.assertEqual(params[nombre_param]["schema"]["format"], "uuid")


if __name__ == "__main__":
    unittest.main()
