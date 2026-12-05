"""Auditor CLI offline de contratos OpenAPI 3.0.3, seguridad y borde API (Issue #36).

Uso:
    py -3.12 scripts/auditar_contratos_openapi.py
    py -3.12 scripts/auditar_contratos_openapi.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from openapi_spec_validator import validate

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

OPENAPI_PATH = ROOT_DIR / "api" / "openapi.yaml"
LUA_PLUGIN_PATH = ROOT_DIR / "gateway" / "plugins" / "bolsa-error-formatter" / "handler.lua"

METODOS_HTTP = {"get", "post", "put", "patch", "delete"}
OPERACIONES_PUBLICAS = {"registrarCuenta", "iniciarSesion", "renovarToken", "obtenerJwks"}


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


def ejecutar_auditoria() -> dict:
    """Ejecuta las 5 puertas QA sobre OpenAPI, seguridad, Pydantic y plugin Kong."""
    spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    hallazgos: list[str] = []

    # 1. Validación estructural OpenAPI 3.0.3
    validate(spec)
    operaciones: dict[str, tuple[str, str, dict]] = {}
    for ruta, item in spec["paths"].items():
        for metodo, op in item.items():
            if metodo in METODOS_HTTP:
                operaciones[op["operationId"]] = (ruta, metodo, op)

    # 2. Validación exhaustiva de ejemplos
    ejemplos_validados = 0

    def _validar_media(origen: str, contenido: dict) -> None:
        nonlocal ejemplos_validados
        media = contenido.get("application/json")
        if not media or "schema" not in media:
            return
        validador = OAS30Validator(
            _expandir_esquema(spec, media["schema"]), format_checker=oas30_format_checker
        )
        if "example" in media:
            ejemplos_validados += 1
            for err in validador.iter_errors(media["example"]):
                hallazgos.append(f"[EJEMPLO] {origen}: {err.message}")
        for nombre_ej, ej in media.get("examples", {}).items():
            ej_res = _resolver_ref(spec, ej)
            if "value" in ej_res:
                ejemplos_validados += 1
                for err in validador.iter_errors(ej_res["value"]):
                    hallazgos.append(f"[EJEMPLO] {origen} ({nombre_ej}): {err.message}")

    for op_id, (ruta, metodo, op) in operaciones.items():
        if op.get("requestBody"):
            req = _resolver_ref(spec, op["requestBody"])
            _validar_media(f"{metodo.upper()} {ruta} ({op_id}) requestBody", req.get("content", {}))
        for cod, resp in op.get("responses", {}).items():
            resp_res = _resolver_ref(spec, resp)
            _validar_media(f"{metodo.upper()} {ruta} ({op_id}) {cod}", resp_res.get("content", {}))

    for nom_resp, resp in spec.get("components", {}).get("responses", {}).items():
        resp_res = _resolver_ref(spec, resp)
        _validar_media(f"components.responses.{nom_resp}", resp_res.get("content", {}))

    # 3. Seguridad Bearer/RBAC y esquemas huérfanos
    seguridad_global = spec.get("security", [])
    publicas, protegidas = set(), set()
    for op_id, (_, _, op) in operaciones.items():
        seg = op.get("security", seguridad_global)
        if seg == []:
            publicas.add(op_id)
        else:
            protegidas.add(op_id)
            if not op.get("x-roles"):
                hallazgos.append(f"[SEGURIDAD] {op_id} protegida sin x-roles")
    if publicas != OPERACIONES_PUBLICAS:
        hallazgos.append(f"[SEGURIDAD] Operaciones públicas inesperadas: {sorted(publicas)}")

    refs: set[str] = set()

    def _walk(nodo) -> None:
        if isinstance(nodo, dict):
            ref = nodo.get("$ref", "")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                refs.add(ref.split("/")[-1])
            for v in nodo.values():
                _walk(v)
        elif isinstance(nodo, list):
            for v in nodo:
                _walk(v)

    _walk(spec["paths"])
    _walk(spec["components"]["responses"])
    cambio = True
    while cambio:
        antes = len(refs)
        for nom in list(refs):
            _walk(spec["components"]["schemas"][nom])
        cambio = len(refs) > antes
    huerfanos = sorted(set(spec["components"]["schemas"]) - refs)
    if huerfanos:
        hallazgos.append(f"[ESQUEMAS] Huérfanos en components.schemas: {huerfanos}")

    # 4. Paridad Pydantic servicio-identidad <-> OpenAPI
    from servicio_identidad.esquemas import LoginRequest, RefreshRequest, TokenResponse

    v_login = OAS30Validator(
        _expandir_esquema(spec, spec["components"]["schemas"]["LoginRequest"]),
        format_checker=oas30_format_checker,
    )
    v_refresh = OAS30Validator(
        _expandir_esquema(spec, spec["components"]["schemas"]["RefreshRequest"]),
        format_checker=oas30_format_checker,
    )
    v_token = OAS30Validator(
        _expandir_esquema(spec, spec["components"]["schemas"]["TokenResponse"]),
        format_checker=oas30_format_checker,
    )
    for nombre, val, muestra in (
        (
            "LoginRequest",
            v_login,
            LoginRequest(correo="qa@uteq.edu.ec", contrasena="Clave-QA-2026").model_dump(
                exclude_defaults=True
            ),
        ),
        ("RefreshRequest", v_refresh, RefreshRequest(refreshToken="rt_qa_2026").model_dump()),
        (
            "TokenResponse",
            v_token,
            TokenResponse(accessToken="jwt.demo", refreshToken="rt.demo", expiresIn=900).model_dump(),
        ),
    ):
        for err in val.iter_errors(muestra):
            hallazgos.append(f"[PYDANTIC] {nombre}: {err.message}")

    # 5. Paridad plugin Lua Kong <-> ErrorResponse
    lua = LUA_PLUGIN_PATH.read_text(encoding="utf-8")
    v_err = OAS30Validator(
        _expandir_esquema(spec, spec["components"]["schemas"]["ErrorResponse"]),
        format_checker=oas30_format_checker,
    )
    bloques = re.findall(r"\[(\d{3})\]\s*=\s*\{(.*?)\n\s*\}", lua, flags=re.DOTALL)
    for status_str, cuerpo in bloques:
        cod = re.search(r'codigo\s*=\s*"([^"]+)"', cuerpo)
        msg = re.search(r'mensaje\s*=\s*"([^"]+)"', cuerpo)
        if not cod or not msg:
            hallazgos.append(f"[KONG-LUA] Entrada HTTP {status_str} incompleta")
            continue
        simulado = {
            "timestamp": "2026-12-04T20:00:00Z",
            "status": int(status_str),
            "codigo": cod.group(1),
            "mensaje": msg.group(1),
            "path": "/api/v1/ofertas",
            "correlationId": "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11",
            "detalles": [],
        }
        for err in v_err.iter_errors(simulado):
            hallazgos.append(f"[KONG-LUA] HTTP {status_str}: {err.message}")

    return {
        "estado": "PASS" if not hallazgos else "FAIL",
        "paths": len(spec["paths"]),
        "operaciones": len(operaciones),
        "operaciones_publicas": len(publicas),
        "operaciones_protegidas": len(protegidas),
        "ejemplos_validados": ejemplos_validados,
        "esquemas_huerfanos": len(huerfanos),
        "codigos_kong_lua": len(bloques),
        "hallazgos": hallazgos,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Auditor QA de contratos OpenAPI, seguridad y Kong.")
    parser.add_argument("--json", action="store_true", help="Imprime el reporte en formato JSON.")
    args = parser.parse_args()

    resultado = ejecutar_auditoria()
    if args.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(
            f"Auditoria OpenAPI/Seguridad/Kong: {resultado['estado']} | "
            f"paths={resultado['paths']} ops={resultado['operaciones']} "
            f"(publicas={resultado['operaciones_publicas']}, protegidas={resultado['operaciones_protegidas']}) | "
            f"ejemplos={resultado['ejemplos_validados']} | "
            f"huerfanos={resultado['esquemas_huerfanos']} | "
            f"kong_lua={resultado['codigos_kong_lua']}"
        )
        for h in resultado["hallazgos"]:
            print(" -", h)
    return 0 if resultado["estado"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
