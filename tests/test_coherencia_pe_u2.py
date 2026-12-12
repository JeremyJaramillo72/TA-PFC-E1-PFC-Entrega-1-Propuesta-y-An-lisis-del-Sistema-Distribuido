"""Pruebas de verificación de configuración y artefactos de GA-SUM-03 / PE-U2.

Comprueba de forma determinista y sin requerir red ni contenedor activo:
1. Reglas de optimización en Dockerfile multietapa, variante de una etapa y .dockerignore.
2. Orquestación en docker-compose.yml (Portainer con versión fija, escalado de
   servicio-ofertas sin container_name, arranque condicionado a salud y max_connections).
3. Balanceo en turno rotativo y resolución DNS en gateway/kong.yml y gateway/Dockerfile.
4. Sincronización de docs/api/openapi.yaml y pruebas automáticas de la colección Postman.
5. Sintaxis válida de los scripts en experimentos/ y analysis/, más integridad básica
   de los CSV crudos ya publicados en data/.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import statistics
import unittest
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


class TestCoherenciaPEU2(unittest.TestCase):
    """Valida invariantes de contenerización, despliegue y experimentos de la Unidad 2."""

    def test_dockerfile_multietapa_optimizado_y_single_stage(self) -> None:
        df_multi = (RAIZ / "src" / "servicio_ofertas" / "Dockerfile").read_text(encoding="utf-8")
        df_single = (RAIZ / "src" / "servicio_ofertas" / "Dockerfile.single").read_text(encoding="utf-8")

        etapas_multi = re.findall(r"^FROM\s+(\S+)", df_multi, re.M)
        self.assertGreaterEqual(len(etapas_multi), 2)
        for imagen in etapas_multi:
            self.assertNotIn(":latest", imagen)
            self.assertRegex(imagen, r":\d+\.\d+\.\d+")

        pos_req = df_multi.find("COPY src/servicio_ofertas/requirements.txt")
        pos_codigo = df_multi.find("COPY src/servicio_ofertas ./src/servicio_ofertas")
        self.assertGreater(pos_req, 0)
        self.assertGreater(pos_codigo, pos_req, "requirements.txt debe copiarse antes del código fuente.")
        self.assertIn("USER appuser", df_multi)
        self.assertIn("HEALTHCHECK", df_multi)

        etapas_single = re.findall(r"^FROM\s+(\S+)", df_single, re.M)
        self.assertEqual(len(etapas_single), 1)
        self.assertNotIn(":latest", etapas_single[0])
        self.assertIn("USER appuser", df_single)
        self.assertIn("HEALTHCHECK", df_single)

        for ruta_ignore in (RAIZ / ".dockerignore", RAIZ / "src" / "servicio_ofertas" / ".dockerignore"):
            self.assertTrue(ruta_ignore.exists(), f"Falta {ruta_ignore}")
            contenido = ruta_ignore.read_text(encoding="utf-8")
            for patron in (".env", "*.pem", "*.key", "__pycache__/"):
                self.assertIn(patron, contenido, f"{ruta_ignore.name} no excluye {patron}")

    def test_docker_compose_portainer_escalado_y_salud(self) -> None:
        compose = yaml.safe_load((RAIZ / "docker-compose.yml").read_text(encoding="utf-8"))
        servicios = compose["services"]
        volumenes = compose["volumes"]

        ofertas = servicios["servicio-ofertas"]
        self.assertNotIn("profiles", ofertas, "servicio-ofertas debe arrancar con 'docker compose up' directo.")
        self.assertNotIn("container_name", ofertas, "container_name bloquea '--scale servicio-ofertas=3'.")
        self.assertEqual(ofertas.get("restart"), "unless-stopped")
        for dep in ("bd-ofertas", "rabbitmq", "servicio-identidad"):
            self.assertEqual(ofertas["depends_on"][dep]["condition"], "service_healthy")

        portainer = servicios["portainer"]
        self.assertNotIn(":latest", portainer["image"])
        self.assertRegex(portainer["image"], r"portainer/portainer-ce:\d+\.\d+\.\d+")
        self.assertEqual(portainer.get("restart"), "unless-stopped")
        self.assertIn("healthcheck", portainer)
        self.assertIn("vol_portainer", volumenes)
        self.assertTrue(any(":ro" in v and "docker.sock" in v for v in portainer["volumes"]))

        cmd_pg = " ".join(servicios["bd-ofertas"]["command"])
        self.assertIn("max_connections=80", cmd_pg)

    def test_kong_balanceo_upstream_ofertas_y_dns(self) -> None:
        gateway_df = (RAIZ / "gateway" / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("FROM kong:3.7.1", gateway_df)
        self.assertIn('KONG_DNS_ORDER="LAST,A,CNAME,SRV"', gateway_df)

        kong_raw = (RAIZ / "gateway" / "kong.yml").read_text(encoding="utf-8").replace(
            "__JWT_PUBLIC_KEY_INDENTED__",
            "          -----BEGIN PUBLIC KEY-----\n          PLACEHOLDER\n          -----END PUBLIC KEY-----",
        )
        kong = yaml.safe_load(kong_raw)
        upstreams = {u["name"]: u for u in kong.get("upstreams", [])}
        self.assertIn("upstream-ofertas", upstreams)
        self.assertEqual(upstreams["upstream-ofertas"].get("algorithm"), "round-robin")
        destinos = [t["target"] for t in upstreams["upstream-ofertas"].get("targets", [])]
        self.assertIn("servicio-ofertas:8003", destinos)

        servicios = {s["name"]: s for s in kong["services"]}
        self.assertEqual(servicios["servicio-ofertas"]["url"], "http://upstream-ofertas:8003")

    def test_contratos_api_y_postman_en_docs_api(self) -> None:
        oficial = (RAIZ / "api" / "openapi.yaml").read_text(encoding="utf-8")
        copia_docs = (RAIZ / "docs" / "api" / "openapi.yaml").read_text(encoding="utf-8")
        self.assertEqual(oficial, copia_docs, "docs/api/openapi.yaml debe coincidir con api/openapi.yaml.")

        ruta_col = RAIZ / "docs" / "api" / "bolsa_uteq_pe_u2.postman_collection.json"
        ruta_env = RAIZ / "docs" / "api" / "bolsa_uteq_pe_u2.postman_environment.json"
        self.assertTrue(ruta_col.exists())
        self.assertTrue(ruta_env.exists())

        col_txt = ruta_col.read_text(encoding="utf-8")
        coleccion = json.loads(col_txt)
        entorno = json.loads(ruta_env.read_text(encoding="utf-8"))
        self.assertTrue(coleccion.get("item"))
        self.assertTrue(entorno.get("values"))
        self.assertIn("pm.test", col_txt)
        self.assertIn("/api/v1/ofertas", col_txt)
        self.assertIn("401", col_txt)

    def test_scripts_experimentales_y_analisis_compilan_sin_errores(self) -> None:
        scripts = (
            RAIZ / "experimentos" / "b1_multistage.py",
            RAIZ / "experimentos" / "b2_fallos.py",
            RAIZ / "experimentos" / "b3_escalado.py",
            RAIZ / "experimentos" / "auditar_entorno_hashes.py",
            RAIZ / "analysis" / "generar_resultados.py",
        )
        for ruta in scripts:
            self.assertTrue(ruta.exists(), f"Falta script {ruta}")
            ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))

    def test_datos_crudos_publicados_y_reglas_de_secretos(self) -> None:
        env_example = (RAIZ / ".env.example").read_text(encoding="utf-8")
        gitignore = (RAIZ / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("PORTAINER_PORT=9000", env_example)
        for patron in (".env", "*.pem", "*.key"):
            self.assertIn(patron, gitignore)

        # B1: 3 repeticiones por variante y reducción clara de tamaño y caché
        with (RAIZ / "data" / "b1_multistage.csv").open(encoding="utf-8", newline="") as f:
            filas_b1 = list(csv.DictReader(f))
        single = [r for r in filas_b1 if r["variante"] == "single-stage"]
        multi = [r for r in filas_b1 if r["variante"] == "multi-stage"]
        self.assertGreaterEqual(len(single), 3)
        self.assertGreaterEqual(len(multi), 3)
        tam_single = statistics.mean(float(r["tamano_mb"]) for r in single)
        tam_multi = statistics.mean(float(r["tamano_mb"]) for r in multi)
        self.assertLess(tam_multi, tam_single * 0.5)
        self.assertLess(
            statistics.mean(float(r["tiempo_build_con_cache_s"]) for r in multi),
            statistics.mean(float(r["tiempo_build_sin_cache_s"]) for r in multi),
        )

        # B3: 3 repeticiones por nivel (1 y 3 réplicas) con >= 500 solicitudes y 20 clientes
        with (RAIZ / "data" / "b3_escalado.csv").open(encoding="utf-8", newline="") as f:
            filas_b3 = list(csv.DictReader(f))
        r1 = [r for r in filas_b3 if int(r["replicas"]) == 1]
        r3 = [r for r in filas_b3 if int(r["replicas"]) == 3]
        self.assertGreaterEqual(len(r1), 3)
        self.assertGreaterEqual(len(r3), 3)
        for fila in filas_b3:
            self.assertGreaterEqual(int(fila["solicitudes_totales"]), 500)
            self.assertGreaterEqual(int(fila["concurrencia"]), 20)

        # B2: si ya está publicado, valida las 5 repeticiones por escenario
        ruta_b2 = RAIZ / "data" / "b2_fallos.csv"
        if ruta_b2.exists():
            with ruta_b2.open(encoding="utf-8", newline="") as f:
                filas_b2 = list(csv.DictReader(f))
            bd = [r for r in filas_b2 if r["escenario"] == "caida_bd"]
            ms = [r for r in filas_b2 if r["escenario"] == "caida_microservicio"]
            self.assertGreaterEqual(len(bd), 5)
            self.assertGreaterEqual(len(ms), 5)


if __name__ == "__main__":
    unittest.main()
