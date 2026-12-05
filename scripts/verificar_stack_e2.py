"""Verificador CLI de integración en vivo contra Kong Gateway (Issue #7).

Permite ejecutar pruebas reproducibles contra el stack Docker Compose levantado y
generar salidas limpias para las evidencias obligatorias de TA-PFC-E2:
    py -3.12 scripts/verificar_stack_e2.py --modo sin-token
    py -3.12 scripts/verificar_stack_e2.py --modo con-token
    py -3.12 scripts/verificar_stack_e2.py --modo todo
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import httpx
import yaml
from openapi_schema_validator import OAS30Validator, oas30_format_checker

ROOT_DIR = Path(__file__).resolve().parent.parent
OPENAPI_PATH = ROOT_DIR / "api" / "openapi.yaml"
ENV_PATH = ROOT_DIR / ".env"


def _cargar_dotenv_si_existe() -> None:
    if not ENV_PATH.exists():
        return
    for linea in ENV_PATH.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip())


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


def _validador(spec: dict, nombre_esquema: str) -> OAS30Validator:
    esquema = _expandir_esquema(spec, spec["components"]["schemas"][nombre_esquema])
    return OAS30Validator(esquema, format_checker=oas30_format_checker)


def _enmascarar_jwt(token: str) -> str:
    if len(token) <= 28:
        return "***"
    return f"{token[:16]}...{token[-10:]}"


def verificar_sin_token(cliente: httpx.Client, spec: dict, como_json: bool) -> bool:
    resp = cliente.get("/api/v1/ofertas")
    cuerpo = resp.json()
    errores = [e.message for e in _validador(spec, "ErrorResponse").iter_errors(cuerpo)]
    ok = resp.status_code == 401 and not errores and bool(resp.headers.get("X-Correlation-ID"))
    if not como_json:
        print(f"[SIN TOKEN] GET {cliente.base_url}/api/v1/ofertas -> HTTP {resp.status_code}")
        print(f"X-Correlation-ID: {resp.headers.get('X-Correlation-ID')}")
        print(f"Validacion OpenAPI ErrorResponse: {'PASS' if not errores else errores}")
        print(json.dumps(cuerpo, ensure_ascii=False, indent=2))
    return ok


def verificar_con_token(cliente: httpx.Client, spec: dict, como_json: bool) -> bool:
    correo = os.getenv("DEMO_GRAD_EMAIL") or os.getenv("DEMO_EMP_EMAIL") or ""
    clave = os.getenv("DEMO_GRAD_INITIAL_SECRET") or os.getenv("DEMO_EMP_INITIAL_SECRET") or ""
    if not correo or not clave:
        print("ERROR: Define DEMO_GRAD_EMAIL/DEMO_GRAD_INITIAL_SECRET en .env.", file=sys.stderr)
        return False

    login = cliente.post("/api/v1/auth/login", json={"correo": correo, "contrasena": clave})
    if login.status_code != 200:
        print(f"ERROR login HTTP {login.status_code}: {login.text}", file=sys.stderr)
        return False
    tok = login.json()
    err_tok = [e.message for e in _validador(spec, "TokenResponse").iter_errors(tok)]

    resp = cliente.get(
        "/api/v1/ofertas",
        params={"page": 1, "size": 5},
        headers={"Authorization": f"Bearer {tok['accessToken']}"},
    )
    cuerpo = resp.json()
    v_oferta = _validador(spec, "Oferta")
    err_items = [e.message for it in cuerpo.get("contenido", []) for e in v_oferta.iter_errors(it)]
    ok = resp.status_code == 200 and not err_tok and not err_items and "pagina" in cuerpo
    if not como_json:
        print(f"[CON TOKEN] POST {cliente.base_url}/api/v1/auth/login -> HTTP {login.status_code} (JWT {_enmascarar_jwt(tok['accessToken'])})")
        print(f"[CON TOKEN] GET {cliente.base_url}/api/v1/ofertas?page=1&size=5 -> HTTP {resp.status_code}")
        print(f"X-Correlation-ID: {resp.headers.get('X-Correlation-ID')}")
        print(f"Validacion OpenAPI TokenResponse/Oferta: {'PASS' if not (err_tok or err_items) else (err_tok + err_items)}")
        print(json.dumps(cuerpo, ensure_ascii=False, indent=2))
    return ok


def main() -> int:
    _cargar_dotenv_si_existe()
    base_por_defecto = os.getenv(
        "BOLSA_GATEWAY_URL",
        f"http://localhost:{os.getenv('KONG_HTTP_PORT', '8000')}",
    ).rstrip("/")

    parser = argparse.ArgumentParser(description="Verificador QA del stack E2 detrás de Kong.")
    parser.add_argument(
        "--modo",
        choices=("todo", "sin-token", "con-token"),
        default="todo",
        help="Escenario a ejecutar.",
    )
    parser.add_argument("--url", default=base_por_defecto, help="URL base del API Gateway.")
    parser.add_argument("--json", action="store_true", help="Salida compacta en JSON.")
    args = parser.parse_args()

    spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    try:
        with httpx.Client(base_url=args.url, timeout=10.0) as cliente:
            jwks = cliente.get("/.well-known/jwks.json")
            if jwks.status_code != 200:
                print(f"ERROR: Kong respondió HTTP {jwks.status_code} en /.well-known/jwks.json", file=sys.stderr)
                return 2

            resultados: dict[str, bool] = {}
            if args.modo in ("todo", "sin-token"):
                resultados["sin_token_401"] = verificar_sin_token(cliente, spec, args.json)
            if args.modo in ("todo", "con-token"):
                resultados["con_token_200"] = verificar_con_token(cliente, spec, args.json)
            if args.json:
                print(json.dumps({"gateway": args.url, "resultados": resultados}, indent=2))
            return 0 if all(resultados.values()) else 1
    except httpx.HTTPError as exc:
        print(
            f"ERROR: No se pudo conectar con Kong Gateway en {args.url} ({exc}). "
            "Inicia Docker Desktop y ejecuta 'docker compose up -d --build'.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
