"""Validador QA reproducible del paquete individual GA-TL-03 (Zambrano-Heiner).

Uso:
    py -3.12 GA-TL-03/Zambrano-Heiner/scripts/validar_taller_ga_tl_03.py
    py -3.12 GA-TL-03/Zambrano-Heiner/scripts/validar_taller_ga_tl_03.py --json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parent.parent
OPENAPI_PATH = ROOT / "docs" / "api" / "openapi.yaml"
REDOCLY_PATH = ROOT / "docs" / "api" / "redocly.yaml"
POSTMAN_COL_PATH = ROOT / "docs" / "api" / "bolsa_ofertas.postman_collection.json"
POSTMAN_ENV_PATH = ROOT / "docs" / "api" / "bolsa_ofertas.postman_environment.json"
MAIN_PDF_PATH = ROOT / "docs" / "main.pdf"
HOJA_SGA_PDF_PATH = ROOT / "docs" / "hoja_sga.pdf"
EVIDENCIAS_DIR = ROOT / "evidencias"

METODOS_HTTP = {"get", "post", "put", "patch", "delete"}
VERBOS_PROHIBIDOS = ("crear", "obtener", "listar", "actualizar", "eliminar", "borrar", "revisar")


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


def ejecutar_validacion() -> dict:
    """Ejecuta las comprobaciones QA de GA-TL-03 y devuelve el reporte estructurado."""
    hallazgos: list[str] = []

    # 1. OpenAPI 3.0.3 + info.contact + info.license
    spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    validate(spec)
    info = spec.get("info", {})
    if spec.get("openapi") != "3.0.3":
        hallazgos.append(f"[OPENAPI] Versión inesperada: {spec.get('openapi')}")
    if not info.get("contact", {}).get("name"):
        hallazgos.append("[OPENAPI] Falta info.contact.name")
    if not info.get("license", {}).get("name"):
        hallazgos.append("[OPENAPI] Falta info.license.name")

    # 2. Reglas REST, BearerAuth, paginación y ErrorResponse único
    seguridad_global = spec.get("security", [])
    if {"BearerAuth": []} not in seguridad_global:
        hallazgos.append("[REST] Falta BearerAuth en security global")

    total_ops = 0
    ejemplos_oa_ok = 0
    oa_req_examples_por_op: dict[tuple[str, str], list] = {}
    oa_examples_por_op: dict[tuple[str, str], dict[int, list]] = {}

    for ruta, item in spec.get("paths", {}).items():
        if not ruta.startswith("/api/v1/"):
            hallazgos.append(f"[REST] Ruta sin versionado /api/v1/: {ruta}")
        segmentos = [s for s in ruta.split("/") if s and not s.startswith("{")]
        for seg in segmentos:
            if any(v in seg.lower() for v in VERBOS_PROHIBIDOS):
                hallazgos.append(f"[REST] Posible verbo en ruta: {ruta}")

        for metodo, op in item.items():
            if metodo not in METODOS_HTTP:
                continue
            total_ops += 1
            m_up = metodo.upper()
            oa_req_examples_por_op[(m_up, ruta)] = []
            oa_examples_por_op[(m_up, ruta)] = {}

            if m_up == "GET" and ruta == "/api/v1/ofertas":
                nombres_p = {
                    _resolver_ref(spec, p)["name"]
                    for p in list(item.get("parameters", [])) + list(op.get("parameters", []))
                }
                if not {"page", "size"} <= nombres_p:
                    hallazgos.append("[REST] GET /api/v1/ofertas sin paginación page/size")

            if op.get("requestBody"):
                rb = _resolver_ref(spec, op["requestBody"])
                media = rb.get("content", {}).get("application/json", {})
                if "schema" in media:
                    val = OAS30Validator(
                        _expandir_esquema(spec, media["schema"]),
                        format_checker=oas30_format_checker,
                    )
                    if "example" in media:
                        errs = [e.message for e in val.iter_errors(media["example"])]
                        if errs:
                            hallazgos.append(f"[EJEMPLO-OA] {m_up} {ruta} req: {errs}")
                        else:
                            ejemplos_oa_ok += 1
                            oa_req_examples_por_op[(m_up, ruta)].append(media["example"])
                    for en, ej in media.get("examples", {}).items():
                        ej_r = _resolver_ref(spec, ej)
                        if "value" in ej_r:
                            errs = [e.message for e in val.iter_errors(ej_r["value"])]
                            if errs:
                                hallazgos.append(f"[EJEMPLO-OA] {m_up} {ruta} req[{en}]: {errs}")
                            else:
                                ejemplos_oa_ok += 1
                                oa_req_examples_por_op[(m_up, ruta)].append(ej_r["value"])

            for cod, resp in op.get("responses", {}).items():
                resp_r = _resolver_ref(spec, resp)
                media = resp_r.get("content", {}).get("application/json", {})
                if cod.isdigit() and int(cod) >= 400:
                    ref_err = media.get("schema", {}).get("$ref")
                    if ref_err != "#/components/schemas/ErrorResponse":
                        hallazgos.append(f"[ERROR] {m_up} {ruta} {cod} no usa ErrorResponse")

                if "schema" in media and cod.isdigit():
                    val = OAS30Validator(
                        _expandir_esquema(spec, media["schema"]),
                        format_checker=oas30_format_checker,
                    )
                    vals = []
                    if "example" in media:
                        errs = [e.message for e in val.iter_errors(media["example"])]
                        if errs:
                            hallazgos.append(f"[EJEMPLO-OA] {m_up} {ruta} {cod}: {errs}")
                        else:
                            ejemplos_oa_ok += 1
                            vals.append(media["example"])
                    for en, ej in media.get("examples", {}).items():
                        ej_r = _resolver_ref(spec, ej)
                        if "value" in ej_r:
                            errs = [e.message for e in val.iter_errors(ej_r["value"])]
                            if errs:
                                hallazgos.append(f"[EJEMPLO-OA] {m_up} {ruta} {cod}[{en}]: {errs}")
                            else:
                                ejemplos_oa_ok += 1
                                vals.append(ej_r["value"])
                    oa_examples_por_op[(m_up, ruta)][int(cod)] = vals

    if total_ops < 5:
        hallazgos.append(f"[REST] Se requieren al menos 5 endpoints, hay {total_ops}")

    # 3. Redocly config válida
    redocly = yaml.safe_load(REDOCLY_PATH.read_text(encoding="utf-8"))
    if "recommended" not in redocly.get("extends", []):
        hallazgos.append("[REDOCLY] redocly.yaml no extiende de recommended")

    # 4. Colección y entorno Postman: paridad 100 % (request + response) y pm.test
    pm_col = json.loads(POSTMAN_COL_PATH.read_text(encoding="utf-8"))
    pm_env = json.loads(POSTMAN_ENV_PATH.read_text(encoding="utf-8"))

    env_vars = {v["key"]: v for v in pm_env.get("values", [])}
    if "baseUrl" not in env_vars or "token" not in env_vars:
        hallazgos.append("[POSTMAN-ENV] Faltan variables baseUrl o token en el entorno")
    elif env_vars["token"].get("value", "") != "":
        hallazgos.append("[POSTMAN-ENV] La variable token debe estar vacía en Git por seguridad")

    pm_requests = 0
    pm_tests = 0
    pm_req_bodies_match = 0
    pm_examples_match = 0

    def _recorrer_pm(items: list[dict]) -> None:
        nonlocal pm_requests, pm_tests, pm_req_bodies_match, pm_examples_match
        for it in items:
            if "item" in it:
                _recorrer_pm(it["item"])
                continue
            pm_requests += 1
            test_events = [
                ev
                for ev in it.get("event", [])
                if ev.get("listen") == "test"
                and any("pm.test(" in ln for ln in ev.get("script", {}).get("exec", []))
            ]
            if test_events:
                pm_tests += 1
            else:
                hallazgos.append(f"[POSTMAN-TEST] Falta script pm.test en '{it.get('name')}'")

            req = it["request"]
            m_up = req["method"].upper()
            raw = req["url"]["raw"] if isinstance(req["url"], dict) else req["url"]
            ruta = raw.replace("{{baseUrl}}", "").split("?")[0].replace(":ofertaId", "{ofertaId}")

            req_raw = (req.get("body", {}).get("raw") or "").strip()
            if req_raw:
                parsed_req = json.loads(req_raw)
                if parsed_req in oa_req_examples_por_op.get((m_up, ruta), []):
                    pm_req_bodies_match += 1
                else:
                    hallazgos.append(f"[POSTMAN-REQ] {m_up} {ruta} difiere de OpenAPI requestBody")

            for resp in it.get("response", []):
                cod = resp["code"]
                body = (resp.get("body") or "").strip()
                if cod == 204 and body == "":
                    pm_examples_match += 1
                    continue
                parsed = json.loads(body)
                if parsed in oa_examples_por_op.get((m_up, ruta), {}).get(cod, []):
                    pm_examples_match += 1
                else:
                    hallazgos.append(
                        f"[POSTMAN-PARIDAD] {m_up} {ruta} ({cod}) '{resp.get('name')}' difiere de OpenAPI"
                    )

    _recorrer_pm(pm_col.get("item", []))

    # 5. Informe compilado obligatorio en Git y capturas fechadas en evidencias/
    if not MAIN_PDF_PATH.exists() or MAIN_PDF_PATH.stat().st_size == 0:
        hallazgos.append(f"[PDF] Falta o está vacío: {MAIN_PDF_PATH.relative_to(ROOT)}")

    capturas = sorted(
        p.name for p in EVIDENCIAS_DIR.glob("*") if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if not capturas:
        hallazgos.append("[EVIDENCIAS] Falta al menos una captura fechada en evidencias/")

    return {
        "estado": "PASS" if not hallazgos else "FAIL",
        "endpoints": total_ops,
        "ejemplos_openapi_ok": ejemplos_oa_ok,
        "postman_requests": pm_requests,
        "postman_con_pm_test": pm_tests,
        "postman_req_paridad": pm_req_bodies_match,
        "postman_ejemplos_exactos": pm_examples_match,
        "main_pdf_ok": MAIN_PDF_PATH.exists() and MAIN_PDF_PATH.stat().st_size > 0,
        "hoja_sga_local": HOJA_SGA_PDF_PATH.exists() and HOJA_SGA_PDF_PATH.stat().st_size > 0,
        "capturas_swagger": capturas,
        "hallazgos": hallazgos,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validador QA individual GA-TL-03 (Zambrano-Heiner).")
    parser.add_argument("--json", action="store_true", help="Muestra el reporte en JSON.")
    args = parser.parse_args()

    res = ejecutar_validacion()
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"GA-TL-03 QA: {res['estado']} | endpoints={res['endpoints']} | "
            f"ejemplos_openapi={res['ejemplos_openapi_ok']} | "
            f"postman_tests={res['postman_con_pm_test']}/{res['postman_requests']} | "
            f"postman_req={res['postman_req_paridad']} | postman_resp={res['postman_ejemplos_exactos']} | "
            f"main_pdf_ok={res['main_pdf_ok']} | capturas={len(res['capturas_swagger'])}"
        )
        for h in res["hallazgos"]:
            print(" -", h)
    return 0 if res["estado"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
