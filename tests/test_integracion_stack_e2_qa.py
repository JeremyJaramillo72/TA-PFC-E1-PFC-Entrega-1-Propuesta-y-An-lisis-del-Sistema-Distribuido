"""Pruebas E2E reales contra el stack contenerizado detrás de Kong Gateway (Issue #7).

Se omiten automáticamente si Kong no responde en ``BOLSA_GATEWAY_URL`` (por defecto
``http://localhost:${KONG_HTTP_PORT:-8000}``). Cuando el stack está levantado con
``docker compose up -d --build``, validan:
1. Rechazo HTTP 401 sin token y con token manipulado (``ErrorResponse`` + ``X-Correlation-ID``).
2. Exposición pública de ``/.well-known/jwks.json``, login ``RS256`` y rotación de ``refreshToken``.
3. Ciclo completo RBAC de ofertas (403 GRADUADO -> 201 EMPRESA -> 201 ADMIN -> 200 listado -> 204 cierre).
4. Propagación exacta de ``X-Correlation-ID`` de extremo a extremo.
5. Validación de payloads inválidos (HTTP 400) a través de Kong sin fuga de trazas.
"""

from __future__ import annotations

import os
import unittest
import uuid
from datetime import date, timedelta
from pathlib import Path

import httpx
import yaml
from openapi_schema_validator import OAS30Validator, oas30_format_checker

ROOT_DIR = Path(__file__).resolve().parent.parent
OPENAPI_PATH = ROOT_DIR / "api" / "openapi.yaml"
ENV_PATH = ROOT_DIR / ".env"


def _cargar_dotenv_si_existe() -> None:
    """Carga variables de ``.env`` sin sobrescribir variables ya exportadas en el entorno."""
    if not ENV_PATH.exists():
        return
    for linea in ENV_PATH.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


_cargar_dotenv_si_existe()
GATEWAY_URL = os.getenv(
    "BOLSA_GATEWAY_URL",
    f"http://localhost:{os.getenv('KONG_HTTP_PORT', '8000')}",
).rstrip("/")


def _gateway_disponible() -> bool:
    try:
        resp = httpx.get(f"{GATEWAY_URL}/.well-known/jwks.json", timeout=1.5)
        return resp.status_code == 200
    except httpx.HTTPError:
        return False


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


@unittest.skipUnless(
    _gateway_disponible(),
    f"Kong Gateway no responde en {GATEWAY_URL}; levantar el stack con 'docker compose up -d --build'.",
)
class TestIntegracionStackE2QA(unittest.TestCase):
    """Pruebas de integración en vivo sobre Kong + servicio-identidad + servicio-ofertas."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
        cls.cliente = httpx.Client(base_url=GATEWAY_URL, timeout=10.0)
        cls.addClassCleanup(cls.cliente.close)

    def _validador(self, nombre_esquema: str) -> OAS30Validator:
        esquema = _expandir_esquema(self.spec, self.spec["components"]["schemas"][nombre_esquema])
        return OAS30Validator(esquema, format_checker=oas30_format_checker)

    def _credenciales_rol(self, prefijo: str) -> tuple[str, str]:
        correo = os.getenv(f"{prefijo}_EMAIL", "").strip()
        clave = os.getenv(f"{prefijo}_INITIAL_SECRET", "").strip()
        if not correo or not clave:
            self.skipTest(f"Definir {prefijo}_EMAIL y {prefijo}_INITIAL_SECRET en .env para probar este rol.")
        return correo, clave

    def _iniciar_sesion(self, prefijo: str) -> dict:
        correo, clave = self._credenciales_rol(prefijo)
        resp = self.cliente.post(
            "/api/v1/auth/login",
            json={"correo": correo, "contrasena": clave},
        )
        self.assertEqual(resp.status_code, 200, f"Login fallido para {prefijo}: {resp.text}")
        self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
        cuerpo = resp.json()
        errores = [e.message for e in self._validador("TokenResponse").iter_errors(cuerpo)]
        self.assertEqual(errores, [], f"TokenResponse inválido: {errores}")
        return cuerpo

    def test_rechazo_sin_token_y_token_manipulado_en_kong(self) -> None:
        """Kong debe rechazar solicitudes sin Bearer o con JWT alterado devolviendo ErrorResponse 401."""
        v_error = self._validador("ErrorResponse")
        for cabeceras in (
            {},
            {"Authorization": "Bearer token.alterado.invalido"},
        ):
            with self.subTest(cabeceras=cabeceras):
                resp = self.cliente.get("/api/v1/ofertas", headers=cabeceras)
                self.assertEqual(resp.status_code, 401)
                cuerpo = resp.json()
                self.assertEqual([e.message for e in v_error.iter_errors(cuerpo)], [])
                cid = resp.headers.get("X-Correlation-ID")
                self.assertTrue(cid)
                uuid.UUID(cid)
                self.assertEqual(cuerpo["correlationId"], cid)

    def test_jwks_publico_y_login_con_rotacion_de_refresh_token(self) -> None:
        """Verifica JWKS público sin claves privadas, login RS256 y rotación única de refresh."""
        resp_jwks = self.cliente.get("/.well-known/jwks.json")
        self.assertEqual(resp_jwks.status_code, 200)
        jwks = resp_jwks.json()
        self.assertEqual([e.message for e in self._validador("Jwks").iter_errors(jwks)], [])
        for campo_privado in ("d", "p", "q", "dp", "dq", "qi"):
            self.assertNotIn(campo_privado, jwks["keys"][0])

        tokens_1 = self._iniciar_sesion("DEMO_GRAD")
        resp_rot = self.cliente.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": tokens_1["refreshToken"]},
        )
        self.assertEqual(resp_rot.status_code, 200, resp_rot.text)
        tokens_2 = resp_rot.json()
        self.assertEqual([e.message for e in self._validador("TokenResponse").iter_errors(tokens_2)], [])
        self.assertNotEqual(tokens_2["refreshToken"], tokens_1["refreshToken"])

        # Reutilizar el refreshToken previo debe fallar con 401 ErrorResponse
        resp_replay = self.cliente.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": tokens_1["refreshToken"]},
        )
        self.assertEqual(resp_replay.status_code, 401)
        self.assertEqual(
            [e.message for e in self._validador("ErrorResponse").iter_errors(resp_replay.json())],
            [],
        )

    def test_ciclo_de_vida_ofertas_rbac_a_traves_de_kong(self) -> None:
        """Flujo completo RBAC: 403 GRADUADO -> 201 EMPRESA -> 201 ADMIN -> 200 listado -> 204 cierre."""
        tok_grad = self._iniciar_sesion("DEMO_GRAD")["accessToken"]
        tok_emp = self._iniciar_sesion("DEMO_EMP")["accessToken"]
        tok_admin = self._iniciar_sesion("DEMO_ADMIN")["accessToken"]

        fecha_futura = (date.today() + timedelta(days=45)).isoformat()
        payload_oferta = {
            "titulo": f"QA Ingeniero Distribuido {uuid.uuid4().hex[:6]}",
            "descripcion": "Validación integral E2E a través de Kong API Gateway y RabbitMQ Outbox.",
            "carrera": "Ingeniería en Software",
            "requisitos": ["Python 3.12", "PostgreSQL", "Docker"],
            "ubicacion": "Quevedo",
            "modalidad": "HIBRIDO",
            "fechaCierre": fecha_futura,
        }

        # 1. GRADUADO no puede crear ofertas (403 ErrorResponse)
        r_forb = self.cliente.post(
            "/api/v1/ofertas",
            json=payload_oferta,
            headers={"Authorization": f"Bearer {tok_grad}"},
        )
        self.assertEqual(r_forb.status_code, 403)
        self.assertEqual(
            [e.message for e in self._validador("ErrorResponse").iter_errors(r_forb.json())],
            [],
        )

        # 2. EMPRESA crea oferta (201 + Location)
        r_creada = self.cliente.post(
            "/api/v1/ofertas",
            json=payload_oferta,
            headers={"Authorization": f"Bearer {tok_emp}"},
        )
        self.assertEqual(r_creada.status_code, 201, r_creada.text)
        self.assertIn("Location", r_creada.headers)
        oferta = r_creada.json()
        self.assertEqual([e.message for e in self._validador("Oferta").iter_errors(oferta)], [])
        self.assertEqual(oferta["estado"], "PENDIENTE_VALIDACION")
        oferta_id = oferta["id"]

        try:
            # 3. ADMIN aprueba la oferta (201 Revision)
            r_rev = self.cliente.post(
                f"/api/v1/ofertas/{oferta_id}/revisiones",
                json={"decision": "APROBADA"},
                headers={"Authorization": f"Bearer {tok_admin}"},
            )
            self.assertEqual(r_rev.status_code, 201, r_rev.text)
            self.assertEqual(
                [e.message for e in self._validador("Revision").iter_errors(r_rev.json())],
                [],
            )

            # 4. GRADUADO consulta catálogo paginado y encuentra la oferta aprobada
            r_list = self.cliente.get(
                "/api/v1/ofertas",
                params={"texto": payload_oferta["titulo"], "page": 1, "size": 10},
                headers={"Authorization": f"Bearer {tok_grad}"},
            )
            self.assertEqual(r_list.status_code, 200, r_list.text)
            cuerpo_list = r_list.json()
            self.assertIn("contenido", cuerpo_list)
            self.assertIn("pagina", cuerpo_list)
            self.assertTrue(any(item["id"] == oferta_id for item in cuerpo_list["contenido"]))
            for item in cuerpo_list["contenido"]:
                self.assertEqual([e.message for e in self._validador("Oferta").iter_errors(item)], [])
        finally:
            # 5. Limpieza: EMPRESA cierra lógicamente la oferta creada (204)
            r_del = self.cliente.delete(
                f"/api/v1/ofertas/{oferta_id}",
                headers={"Authorization": f"Bearer {tok_emp}"},
            )
            self.assertEqual(r_del.status_code, 204, r_del.text)

    def test_propagacion_x_correlation_id_extremo_a_extremo(self) -> None:
        """Kong y los microservicios preservan exactamente un X-Correlation-ID UUID enviado."""
        cid = str(uuid.uuid4())
        tok_grad = self._iniciar_sesion("DEMO_GRAD")["accessToken"]

        r_ok = self.cliente.get(
            "/api/v1/ofertas",
            headers={"Authorization": f"Bearer {tok_grad}", "X-Correlation-ID": cid},
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.headers.get("X-Correlation-ID"), cid)

        r_err = self.cliente.get("/api/v1/ofertas", headers={"X-Correlation-ID": cid})
        self.assertEqual(r_err.status_code, 401)
        self.assertEqual(r_err.headers.get("X-Correlation-ID"), cid)
        self.assertEqual(r_err.json()["correlationId"], cid)

    def test_rechazo_payload_invalido_en_ofertas_via_kong(self) -> None:
        """Payload inválido en POST /api/v1/ofertas retorna HTTP 400 ErrorResponse con detalles."""
        tok_emp = self._iniciar_sesion("DEMO_EMP")["accessToken"]
        resp = self.cliente.post(
            "/api/v1/ofertas",
            json={"titulo": "Dev", "requisitos": []},
            headers={"Authorization": f"Bearer {tok_emp}"},
        )
        self.assertEqual(resp.status_code, 400, resp.text)
        cuerpo = resp.json()
        self.assertEqual([e.message for e in self._validador("ErrorResponse").iter_errors(cuerpo)], [])
        self.assertTrue(cuerpo["detalles"])


if __name__ == "__main__":
    unittest.main()
