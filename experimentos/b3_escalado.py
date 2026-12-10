#!/usr/bin/env python3
"""Experimento B3 (GA-SUM-03 / PE-U2): núcleo de carga concurrente y exportación CSV.

Ejecuta corridas de carga HTTP concurrente (``httpx`` o ``hey``) sobre
``GET /api/v1/ofertas?page=1&size=20`` y calcula latencia media, percentil 95 (p95),
rendimiento (RPS) y porcentaje de errores, generando ``data/b3_escalado.csv``.
"""

from __future__ import annotations

import argparse
import csv
import io
import math
import shutil
import statistics
import subprocess
import sys
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

RAIZ = Path(__file__).resolve().parent.parent
ENV_LOCAL = RAIZ / ".env"
ENV_EJEMPLO = RAIZ / ".env.example"
COMPOSE_FILE = RAIZ / "docker-compose.yml"
KONG_CFG = RAIZ / "gateway" / "kong.yml"
CSV_SALIDA = RAIZ / "data" / "b3_escalado.csv"

COLUMNAS_CSV = (
    "repeticion",
    "replicas",
    "solicitudes_totales",
    "concurrencia",
    "latencia_media_ms",
    "latencia_p95_ms",
    "rps",
    "errores_pct",
    "timestamp_utc",
)


def cargar_env(ruta: Path) -> dict[str, str]:
    """Lee pares CLAVE=VALOR de .env sin exponer secretos por pantalla."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No existe {ruta}. Copie primero .env.example a .env antes de ejecutar B3."
        )
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def calcular_percentil(valores: list[float], percentil: float) -> float:
    """Calcula el percentil por interpolación lineal sobre una lista de latencias."""
    if not valores:
        raise ValueError("No se puede calcular percentil de una lista vacía.")
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return ordenados[0]
    pos = (len(ordenados) - 1) * (percentil / 100.0)
    inf = math.floor(pos)
    sup = math.ceil(pos)
    if inf == sup:
        return ordenados[inf]
    return ordenados[inf] + (ordenados[sup] - ordenados[inf]) * (pos - inf)


def autenticar(url_base: str, correo: str, contrasena: str) -> str:
    """Obtiene un JWT RS256 desde servicio-identidad vía Kong sin imprimir credenciales."""
    with httpx.Client(timeout=10.0) as cliente:
        resp = cliente.post(
            f"{url_base.rstrip('/')}/api/v1/auth/login",
            json={"correo": correo, "contrasena": contrasena},
            headers={"Accept": "application/json", "X-Correlation-ID": str(uuid.uuid4())},
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Fallo autenticando {correo}: HTTP {resp.status_code} -> {resp.text[:200]}")
    token = resp.json().get("accessToken")
    if not token:
        raise RuntimeError(f"La respuesta de login para {correo} no incluyó accessToken.")
    return str(token)


def ejecutar_carga_httpx(
    url_objetivo: str, token: str, solicitudes: int, concurrencia: int, timeout_s: float = 10.0
) -> dict[str, Any]:
    """Ejecuta `solicitudes` GET concurrentes con `concurrencia` hilos y recolecta métricas crudas."""
    lock = threading.Lock()
    pendientes = iter(range(solicitudes))
    latencias_ms: list[float] = []
    codigos: Counter[str] = Counter()
    replicas_vistas: Counter[str] = Counter()
    errores = 0

    def trabajador() -> None:
        nonlocal errores
        local_lat: list[float] = []
        local_codigos: Counter[str] = Counter()
        local_replicas: Counter[str] = Counter()
        local_err = 0
        headers_base = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

        with httpx.Client(timeout=timeout_s) as cliente:
            while True:
                with lock:
                    idx = next(pendientes, None)
                if idx is None:
                    break
                t0 = time.perf_counter()
                try:
                    resp = cliente.get(
                        url_objetivo,
                        headers={**headers_base, "X-Correlation-ID": str(uuid.uuid4())},
                    )
                    local_lat.append((time.perf_counter() - t0) * 1000.0)
                    local_codigos[str(resp.status_code)] += 1
                    host = resp.headers.get("X-Replica-Host")
                    if host:
                        local_replicas[host] += 1
                    if resp.status_code != 200:
                        local_err += 1
                except Exception as exc:
                    local_lat.append((time.perf_counter() - t0) * 1000.0)
                    local_codigos[f"EXC:{type(exc).__name__}"] += 1
                    local_err += 1

        with lock:
            latencias_ms.extend(local_lat)
            codigos.update(local_codigos)
            replicas_vistas.update(local_replicas)
            errores += local_err

    t_inicio = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrencia) as pool:
        futuros = [pool.submit(trabajador) for _ in range(concurrencia)]
        for fut in futuros:
            fut.result()
    duracion_s = max(time.perf_counter() - t_inicio, 1e-6)

    return {
        "solicitudes": len(latencias_ms),
        "latencia_media_ms": round(statistics.mean(latencias_ms), 3),
        "latencia_p95_ms": round(calcular_percentil(latencias_ms, 95.0), 3),
        "rps": round(len(latencias_ms) / duracion_s, 3),
        "errores_pct": round((errores / len(latencias_ms)) * 100.0, 3),
        "codigos": dict(sorted(codigos.items())),
        "replicas": dict(sorted(replicas_vistas.items())),
    }


def parsear_salida_hey_csv(salida_csv: str, duracion_s: float, solicitudes_esperadas: int) -> dict[str, Any]:
    """Parsea la salida `-o csv` de `hey` para calcular media, p95, RPS y porcentaje de errores."""
    lector = csv.DictReader(io.StringIO(salida_csv))
    latencias_ms: list[float] = []
    codigos: Counter[str] = Counter()
    errores = 0
    for fila in lector:
        latencias_ms.append(float(fila["response-time"]) * 1000.0)
        codigo = str(fila["status-code"]).strip()
        codigos[codigo] += 1
        if codigo != "200":
            errores += 1
    if len(latencias_ms) != solicitudes_esperadas:
        raise RuntimeError(
            f"hey reportó {len(latencias_ms)} muestras cuando se esperaban {solicitudes_esperadas}."
        )
    return {
        "solicitudes": len(latencias_ms),
        "latencia_media_ms": round(statistics.mean(latencias_ms), 3),
        "latencia_p95_ms": round(calcular_percentil(latencias_ms, 95.0), 3),
        "rps": round(len(latencias_ms) / max(duracion_s, 1e-6), 3),
        "errores_pct": round((errores / len(latencias_ms)) * 100.0, 3),
        "codigos": dict(sorted(codigos.items())),
        "replicas": {},
    }


def ejecutar_carga_hey(url_objetivo: str, token: str, solicitudes: int, concurrencia: int) -> dict[str, Any]:
    """Ejecuta carga concurrente usando `hey -o csv` cuando el binario está disponible."""
    bin_hey = shutil.which("hey")
    if not bin_hey:
        raise FileNotFoundError("No se encontró el binario 'hey' en el PATH del sistema.")
    cmd = [
        bin_hey, "-n", str(solicitudes), "-c", str(concurrencia), "-o", "csv",
        "-H", f"Authorization: Bearer {token}", "-H", "Accept: application/json", url_objetivo,
    ]
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=RAIZ, text=True, encoding="utf-8", errors="replace", capture_output=True, check=True)
    return parsear_salida_hey_csv(res.stdout, time.perf_counter() - t0, solicitudes)


def escribir_csv_b3(ruta: Path, filas: list[dict[str, Any]]) -> None:
    """Escribe el archivo CSV crudo de B3 con el contrato exacto de columnas."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_CSV)
        escritor.writeheader()
        escritor.writerows(filas)


def verificar_prerequisitos(args: argparse.Namespace) -> int:
    """Valida rutas de configuración, herramientas y parámetros sin tocar Docker ni escribir CSV."""
    errores: list[str] = []
    for ruta in (ENV_EJEMPLO, COMPOSE_FILE, KONG_CFG):
        if not ruta.exists():
            errores.append(f"Falta archivo requerido: {ruta.relative_to(RAIZ)}")
    if args.motor == "hey" and not shutil.which("hey"):
        errores.append("Se solicitó --motor hey, pero 'hey' no está instalado en PATH.")
    if not args.permitir_prueba_corta:
        if args.solicitudes < 500:
            errores.append(f"solicitudes={args.solicitudes} es menor que el mínimo oficial (500).")
        if args.concurrencia < 20:
            errores.append(f"concurrencia={args.concurrencia} es menor que el mínimo oficial (20).")
        if args.repeticiones < 3:
            errores.append(f"repeticiones={args.repeticiones} es menor que el mínimo oficial (3).")
    if errores:
        for err in errores:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print("[OK] Prerrequisitos de B3 (núcleo de carga) verificados:")
    print(f"  - Motor carga  -> {args.motor}")
    print(f"  - Carga/corr.  -> {args.solicitudes} solicitudes, {args.concurrencia} clientes, {args.repeticiones} repeticiones")
    print(f"  - Archivo CSV  -> {args.salida.relative_to(RAIZ) if args.salida.is_relative_to(RAIZ) else args.salida}")
    print(f"  - Columnas     -> {','.join(COLUMNAS_CSV)}")
    return 0


def ejecutar_corridas_directas(args: argparse.Namespace) -> int:
    """Ejecuta las repeticiones sobre el nivel de réplicas activo y guarda el CSV."""
    if verificar_prerequisitos(args) != 0:
        return 1
    env_vars = cargar_env(ENV_LOCAL)
    url_base = args.url_base or f"http://localhost:{env_vars.get('KONG_HTTP_PORT', '8000')}"
    url_objetivo = f"{url_base.rstrip('/')}/api/v1/ofertas?page=1&size=20"
    token_emp = autenticar(url_base, env_vars["DEMO_EMP_EMAIL"], env_vars["DEMO_EMP_INITIAL_SECRET"])

    filas: list[dict[str, Any]] = []
    for rep in range(1, args.repeticiones + 1):
        res = (
            ejecutar_carga_hey(url_objetivo, token_emp, args.solicitudes, args.concurrencia)
            if args.motor == "hey"
            else ejecutar_carga_httpx(url_objetivo, token_emp, args.solicitudes, args.concurrencia)
        )
        filas.append({
            "repeticion": rep,
            "replicas": args.replicas_actuales,
            "solicitudes_totales": args.solicitudes,
            "concurrencia": args.concurrencia,
            "latencia_media_ms": res["latencia_media_ms"],
            "latencia_p95_ms": res["latencia_p95_ms"],
            "rps": res["rps"],
            "errores_pct": res["errores_pct"],
            "timestamp_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        })
        print(
            f"[B3] rep={rep}/{args.repeticiones} | replicas={args.replicas_actuales} | "
            f"media={res['latencia_media_ms']:.2f} ms | p95={res['latencia_p95_ms']:.2f} ms | "
            f"RPS={res['rps']:.2f} | errores={res['errores_pct']:.2f}%"
        )
        if rep < args.repeticiones:
            time.sleep(2)
    escribir_csv_b3(args.salida, filas)
    return 0


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Experimento B3 (PE-U2): núcleo de carga concurrente.")
    parser.add_argument("--repeticiones", type=int, default=3, help="Repeticiones por corrida (mínimo 3).")
    parser.add_argument("--solicitudes", type=int, default=600, help="Solicitudes totales por corrida (mínimo 500).")
    parser.add_argument("--concurrencia", type=int, default=20, help="Clientes simultáneos por corrida (mínimo 20).")
    parser.add_argument("--replicas-actuales", type=int, default=1, help="Número de réplicas activas en el entorno.")
    parser.add_argument("--motor", choices=("httpx", "hey"), default="httpx", help="Motor de carga concurrente.")
    parser.add_argument("--url-base", type=str, default="", help="URL base alternativa.")
    parser.add_argument("--salida", type=Path, default=CSV_SALIDA, help="Ruta de salida del CSV crudo.")
    parser.add_argument("--permitir-prueba-corta", action="store_true", help="Permite valores menores a 500/20/3.")
    parser.add_argument("--verificar", action="store_true", help="Valida configuración y parámetros sin ejecutar carga.")
    return parser


def main() -> int:
    args = construir_parser().parse_args()
    if args.verificar:
        return verificar_prerequisitos(args)
    return ejecutar_corridas_directas(args)


if __name__ == "__main__":
    raise SystemExit(main())
