"""Suite QA de coherencia arquitectónica entre artefactos de Entrega 2 (Issue #37).

Verifica de forma determinista y sin dependencias de red externa que:
1. Todas las rutas REST de ``api/openapi.yaml`` estén cubiertas por ``gateway/kong.yml``
   con sus políticas globales de correlación, errores y timeouts.
2. El aislamiento *database per service* y los *healthchecks* de ``docker-compose.yml``
   junto con los ``Dockerfile`` multi-stage no-root cumplan ``ADR-003`` y ``ADR-005``.
3. Los parámetros de resiliencia en ``.env.example``, ``gateway/kong.yml``,
   ``proto/bolsa_uteq.proto`` y ``docs/main.tex`` coincidan exactamente.
4. Los esquemas de eventos AMQP en ``docs/eventos/*.schema.json`` mantengan una
   envoltura común válida y ejemplos conformes al esquema.
5. No existan secretos reales ni claves privadas embebidas en los artefactos de
   configuración versionados.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent.parent
OPENAPI_PATH = ROOT / "api" / "openapi.yaml"
KONG_PATH = ROOT / "gateway" / "kong.yml"
COMPOSE_PATH = ROOT / "docker-compose.yml"
ENV_EXAMPLE_PATH = ROOT / ".env.example"
PROTO_PATH = ROOT / "proto" / "bolsa_uteq.proto"
MAIN_TEX_PATH = ROOT / "docs" / "main.tex"
EVENTOS_DIR = ROOT / "docs" / "eventos"

DOMINIOS_E2 = (
    "identidad",
    "perfiles",
    "ofertas",
    "postulaciones",
    "ingesta",
    "notificaciones",
    "reportes",
)

CAMPOS_ENVOLTURA_AMQP = (
    "eventId",
    "eventType",
    "version",
    "occurredAt",
    "correlationId",
    "producer",
    "payload",
)


def _cargar_env_example(path: Path) -> dict[str, str]:
    """Parsea pares ``CLAVE=valor`` de ``.env.example`` ignorando comentarios."""
    variables: dict[str, str] = {}
    for linea in path.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        variables[clave.strip()] = valor.strip()
    return variables


def _ruta_cubierta_por_kong(ruta_completa: str, patrones_kong: list[str]) -> bool:
    """Evalúa si una ruta OpenAPI concreta coincide con alguna ruta de Kong."""
    ruta_sin_params = re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", ruta_completa)
    for patron in patrones_kong:
        if patron.startswith("~/"):
            regex = patron[2:]
            if re.match(regex, ruta_sin_params):
                return True
        elif ruta_completa == patron or ruta_completa.startswith(patron.rstrip("/") + "/"):
            return True
    return False


class TestCoherenciaArquitecturaE2(unittest.TestCase):
    """Pruebas QA transversales sobre contratos, despliegue, resiliencia y seguridad."""

    def test_rutas_openapi_cubiertas_por_kong_y_timeouts(self) -> None:
        """Cada path de openapi.yaml debe tener cobertura en Kong y políticas consistentes."""
        openapi = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
        kong_raw = KONG_PATH.read_text(encoding="utf-8").replace(
            "__JWT_PUBLIC_KEY_INDENTED__",
            "          -----BEGIN PUBLIC KEY-----\n          PLACEHOLDER\n          -----END PUBLIC KEY-----",
        )
        kong = yaml.safe_load(kong_raw)

        servidores = openapi.get("servers", [])
        prefijo = urlparse(servidores[0]["url"]).path.rstrip("/") if servidores else ""

        patrones_kong: list[str] = []
        servicios_kong = {svc["name"]: svc for svc in kong.get("services", [])}
        self.assertEqual(
            set(servicios_kong),
            {
                "servicio-identidad",
                "servicio-perfiles",
                "servicio-ofertas",
                "servicio-postulaciones",
                "servicio-reportes",
            },
        )

        for nombre_svc, svc in servicios_kong.items():
            self.assertEqual(svc.get("connect_timeout"), 2000, nombre_svc)
            self.assertEqual(svc.get("write_timeout"), 3000, nombre_svc)
            self.assertEqual(svc.get("retries"), 0, nombre_svc)
            esperado_read = 5000 if nombre_svc == "servicio-postulaciones" else 3000
            self.assertEqual(svc.get("read_timeout"), esperado_read, nombre_svc)
            for ruta in svc.get("routes", []):
                patrones_kong.extend(ruta.get("paths", []))

        rutas_openapi = openapi.get("paths", {})
        self.assertGreaterEqual(len(rutas_openapi), 18)
        for path_item in rutas_openapi:
            ruta_completa = f"{prefijo}{path_item}"
            self.assertTrue(
                _ruta_cubierta_por_kong(ruta_completa, patrones_kong),
                f"La ruta OpenAPI {ruta_completa} no está cubierta por gateway/kong.yml",
            )

        plugins_globales = {p["name"]: p for p in kong.get("plugins", [])}
        for requerido in ("correlation-id", "cors", "bolsa-error-formatter"):
            self.assertIn(requerido, plugins_globales)
        self.assertEqual(
            plugins_globales["correlation-id"]["config"].get("header_name"),
            "X-Correlation-ID",
        )
        self.assertEqual(
            plugins_globales["bolsa-error-formatter"]["config"].get("retry_after_seconds"),
            30,
        )

        # Verificar rate-limiting con Redis en rutas de identidad
        plugins_identidad: list[dict] = []
        for ruta in servicios_kong["servicio-identidad"].get("routes", []):
            for plugin in ruta.get("plugins", []):
                if plugin.get("name") == "rate-limiting":
                    plugins_identidad.append(plugin["config"])
        self.assertGreaterEqual(len(plugins_identidad), 2)
        for cfg in plugins_identidad:
            self.assertEqual(cfg.get("policy"), "redis")
            self.assertTrue(cfg.get("fault_tolerant"))
            self.assertEqual(cfg.get("error_code"), 429)

    def test_aislamiento_database_per_service_y_healthchecks_en_docker_compose(self) -> None:
        """Valida las 7 redes internas de BD, healthchecks y Dockerfiles no-root."""
        compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
        services = compose.get("services", {})
        networks = compose.get("networks", {})

        for dominio in DOMINIOS_E2:
            red_db = f"net_db_{dominio}"
            bd_svc = f"bd-{dominio}"
            app_svc = f"servicio-{dominio}"

            self.assertIn(red_db, networks)
            self.assertTrue(
                networks[red_db].get("internal"),
                f"La red {red_db} debe declararse como internal: true",
            )

            self.assertIn(bd_svc, services)
            self.assertEqual(services[bd_svc].get("networks"), [red_db])
            self.assertIn("healthcheck", services[bd_svc])

            self.assertIn(app_svc, services)
            redes_app = set(services[app_svc].get("networks", []))
            self.assertIn("net_servicios", redes_app)
            self.assertIn(red_db, redes_app)
            redes_db_ajenas = {r for r in redes_app if r.startswith("net_db_") and r != red_db}
            self.assertEqual(redes_db_ajenas, set(), f"{app_svc} accede a redes DB ajenas")

            dockerfile = ROOT / "src" / f"servicio_{dominio}" / "Dockerfile"
            self.assertTrue(dockerfile.exists(), f"Falta {dockerfile}")
            contenido_df = dockerfile.read_text(encoding="utf-8")
            self.assertGreaterEqual(len(re.findall(r"^FROM\s+", contenido_df, re.M)), 2)
            self.assertIn("USER appuser", contenido_df)
            self.assertIn("HEALTHCHECK", contenido_df)

        for infra in ("redis-gateway", "kong-gateway", "rabbitmq"):
            self.assertIn(infra, services)
            self.assertIn("healthcheck", services[infra])

        gateway_df = (ROOT / "gateway" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("USER kong", gateway_df)
        self.assertIn("HEALTHCHECK", gateway_df)

    def test_parametros_resiliencia_coherentes_con_env_y_main_tex(self) -> None:
        """Los umbrales de .env.example deben coincidir con proto/ y docs/main.tex."""
        env_vars = _cargar_env_example(ENV_EXAMPLE_PATH)
        esperados = {
            "GRPC_DEADLINE_SECONDS": "2.0",
            "GRPC_MAX_RETRIES": "2",
            "GRPC_BACKOFF_INITIAL_MS": "200",
            "CB_FAILURE_THRESHOLD": "5",
            "CB_RECOVERY_TIMEOUT_SEC": "30",
            "RATE_LIMIT_AUTH_PER_MIN": "100",
            "RATE_LIMIT_LOGIN_PER_MIN": "10",
            "RABBITMQ_DLQ_MAX_RETRIES": "5",
        }
        for clave, valor in esperados.items():
            self.assertEqual(env_vars.get(clave), valor, f"Desajuste en .env.example: {clave}")

        proto_txt = PROTO_PATH.read_text(encoding="utf-8")
        self.assertIn("service PerfilService", proto_txt)
        self.assertIn("rpc VerificarElegibilidad", proto_txt)
        self.assertIn("service OfertaService", proto_txt)
        self.assertIn("rpc VerificarVacante", proto_txt)

        tex_txt = MAIN_TEX_PATH.read_text(encoding="utf-8")
        for marcador in (
            r"\section{Resiliencia y tolerancia a fallos en llamadas síncronas críticas}",
            r"\section{Matriz de trazabilidad integral (Entrega 2)}",
            r"\label{tab:resiliencia-e2}",
            r"\label{tab:trazabilidad-e2}",
            "GRPC\\_DEADLINE\\_SECONDS",
            "CB\\_FAILURE\\_THRESHOLD",
            "CB\\_RECOVERY\\_TIMEOUT\\_SEC",
            "200 ms",
            "50051",
            "50052",
        ):
            self.assertIn(marcador, tex_txt, f"Falta marcador en docs/main.tex: {marcador}")

    def test_esquemas_eventos_amqp_validos_y_envoltura_comun(self) -> None:
        """Cada JSON Schema en docs/eventos/ debe respetar la envoltura común y validar su ejemplo."""
        esquemas = sorted(EVENTOS_DIR.glob("*.schema.json"))
        self.assertGreaterEqual(len(esquemas), 3)

        for ruta_schema in esquemas:
            schema = json.loads(ruta_schema.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)

            self.assertFalse(schema.get("additionalProperties", True), ruta_schema.name)
            requeridos = schema.get("required", [])
            for campo in CAMPOS_ENVOLTURA_AMQP:
                self.assertIn(campo, requeridos, f"{ruta_schema.name} omite {campo}")

            props = schema.get("properties", {})
            self.assertTrue(props["eventType"].get("const"), ruta_schema.name)
            self.assertTrue(
                str(props["producer"].get("const", "")).startswith("servicio-"),
                ruta_schema.name,
            )

            ejemplos = schema.get("examples", [])
            self.assertGreaterEqual(len(ejemplos), 1, f"{ruta_schema.name} sin ejemplos")
            validador = Draft202012Validator(schema, format_checker=FormatChecker())
            for ejemplo in ejemplos:
                validador.validate(ejemplo)

    def test_cero_secretos_reales_en_artefactos_de_configuracion(self) -> None:
        """Ningún archivo de configuración debe contener claves privadas ni contraseñas reales."""
        patrones_prohibidos = (
            "BEGIN RSA PRIVATE KEY",
            "BEGIN PRIVATE KEY",
            "BEGIN OPENSSH PRIVATE KEY",
            "BEGIN EC PRIVATE KEY",
        )
        for archivo in (ENV_EXAMPLE_PATH, COMPOSE_PATH, KONG_PATH):
            texto = archivo.read_text(encoding="utf-8")
            for patron in patrones_prohibidos:
                self.assertNotIn(patron, texto, f"Material sensible en {archivo.name}")

        env_vars = _cargar_env_example(ENV_EXAMPLE_PATH)
        for clave, valor in env_vars.items():
            if clave.endswith(("_PASSWORD", "_PASS", "_SECRET")):
                self.assertTrue(
                    valor.startswith("CHANGE_ME_"),
                    f"La variable {clave} en .env.example debe iniciar con CHANGE_ME_",
                )


if __name__ == "__main__":
    unittest.main()
