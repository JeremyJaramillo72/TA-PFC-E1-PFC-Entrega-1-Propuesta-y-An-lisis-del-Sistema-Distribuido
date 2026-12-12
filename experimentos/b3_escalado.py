#!/usr/bin/env python3
"""Experimento B3 (GA-SUM-03 / PE-U2): escalado horizontal de servicio-ofertas.

Compara 1 réplica frente a 3 réplicas de ``servicio-ofertas`` detrás de Kong API Gateway
(``http://localhost:8000``) aplicando carga concurrente sobre ``GET /api/v1/ofertas?page=1&size=20``.

Mide en cada repetición (por defecto 3 repeticiones por nivel, 600 solicitudes, 20 clientes):
  - Latencia media (ms)
  - Percentil 95 de latencia (ms)
  - Rendimiento en solicitudes por segundo (RPS)
  - Porcentaje de errores (%) con desglose detallado de códigos HTTP y reparto X-Replica-Host

Salida cruda: ``data/b3_escalado.csv`` (sin editar a mano).

Uso desde la raíz del repositorio (cmd.exe):
    python experimentos/b3_escalado.py --verificar
    python experimentos/b3_escalado.py
    python experimentos/b3_escalado.py --motor hey
"""

from __future__ import annotations

import argparse
import csv
import io
import json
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

SEMILLAS_OFERTA = (
    ("Desarrollador Backend Python/FastAPI", "Implementación de microservicios REST y pruebas de carga.", "Ingeniería en Software", ["Python 3.12", "FastAPI", "PostgreSQL"], "Quevedo", "HIBRIDO"),
    ("Ingeniero de Datos PostgreSQL", "Modelado relacional, particionamiento y optimización de consultas.", "Ingeniería en Software", ["PostgreSQL", "SQL", "Docker"], "Quevedo", "REMOTO"),
    ("Especialista DevOps y Contenedores", "Orquestación con Docker Compose, Kong API Gateway y observabilidad.", "Tecnologías de la Información", ["Docker", "Linux", "Nginx"], "Guayaquil", "HIBRIDO"),
    ("Desarrollador Frontend React/TypeScript", "Construcción de interfaces web accesibles conectadas a APIs REST.", "Ingeniería en Software", ["TypeScript", "React", "REST"], "Quito", "REMOTO"),
    ("Analista QA y Automatización", "Diseño de pruebas contractuales OpenAPI, Postman y estrés HTTP.", "Ingeniería en Software", ["Postman", "Python", "OpenAPI"], "Quevedo", "PRESENCIAL"),
)


def ejecutar_cmd(cmd: list[str], *, capturar: bool = True, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Ejecuta un subproceso desde la raíz del repositorio."""
    return subprocess.run(
        cmd,
        cwd=RAIZ,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capturar,
        check=check,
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
    frac = pos - inf
    return ordenados[inf] + (ordenados[sup] - ordenados[inf]) * frac


def parsear_contenedores_compose(salida: str) -> list[dict[str, Any]]:
    """Soporta tanto NDJSON como arreglo JSON en `docker compose ps --format json`."""
    limpio = salida.strip()
    if not limpio:
        return []
    if limpio.startswith("["):
        datos = json.loads(limpio)
        return list(datos) if isinstance(datos, list) else []
    registros: list[dict[str, Any]] = []
    for linea in limpio.splitlines():
        texto = linea.strip()
        if texto:
            registros.append(json.loads(texto))
    return registros


def esperar_servicio_saludable(servicio: str, esperados: int, espera_max_s: int = 120) -> list[str]:
    """Espera hasta que existan exactamente `esperados` contenedores running + healthy."""
    limite = time.perf_counter() + espera_max_s
    ultimo_resumen: list[str] = []
    while True:
        res = ejecutar_cmd(["docker", "compose", "ps", "--format", "json", servicio], check=False)
        contenedores = parsear_contenedores_compose(res.stdout) if res.returncode == 0 else []
        activos = [c for c in contenedores if str(c.get("State", "")).lower() == "running"]
        saludables = [c for c in activos if str(c.get("Health", "")).lower() == "healthy"]
        ultimo_resumen = [
            f"{c.get('Name', c.get('ID', '?'))}:{c.get('State', '?')}/{c.get('Health', '?')}"
            for c in contenedores
        ]
        if len(activos) == esperados and len(saludables) == esperados:
            return [str(c.get("Name") or c.get("ID")) for c in saludables]
        if time.perf_counter() > limite:
            raise TimeoutError(
                f"Tiempo límite esperando {esperados} réplica(s) saludable(s) de {servicio}. "
                f"Estado actual: {ultimo_resumen}"
            )
        time.sleep(2)


def escalar_y_esperar_saludables(replicas: int, espera_max_s: int = 120) -> list[str]:
    """Escala servicio-ofertas al número de réplicas indicado y espera estado healthy."""
    print(f"\n[B3] Escalando servicio-ofertas a {replicas} réplica(s)...")
    ejecutar_cmd(
        ["docker", "compose", "up", "-d", "--scale", f"servicio-ofertas={replicas}", "--no-recreate"],
        capturar=False,
    )
    nombres = esperar_servicio_saludable("servicio-ofertas", replicas, espera_max_s=espera_max_s)
    print(f"[B3] Réplicas saludables ({len(nombres)}): {', '.join(nombres)}")
    return nombres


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


def verificar_limite_tasa(url_base: str, token: str, solicitudes_minimas: int, ignorar: bool) -> int | None:
    """Verifica que Kong no bloquee con 429 la ráfaga del benchmark."""
    with httpx.Client(timeout=10.0) as cliente:
        resp = cliente.get(
            f"{url_base.rstrip('/')}/api/v1/ofertas",
            params={"page": 1, "size": 1},
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "X-Correlation-ID": str(uuid.uuid4()),
            },
        )
    limite_hdr = resp.headers.get("X-RateLimit-Limit-Minute") or resp.headers.get("RateLimit-Limit")
    limite = int(limite_hdr) if limite_hdr and limite_hdr.isdigit() else None
    if limite is not None and limite < solicitudes_minimas:
        msg = (
            f"Kong tiene activo límite de {limite} req/min (< {solicitudes_minimas} requeridas por corrida). "
            "Edite RATE_LIMIT_AUTH_PER_MIN=20000 en su .env local y ejecute:\n"
            "  docker compose up -d --force-recreate kong-gateway"
        )
        if not ignorar:
            raise RuntimeError(msg)
        print(f"[AVISO] {msg}")
    elif limite is not None:
        print(f"[B3] Límite de tasa activo en Kong verificado: {limite} req/min.")
    return limite


def asegurar_ofertas_semilla(url_base: str, token_emp: str, token_admin: str, minimo: int = 5) -> int:
    """Garantiza ofertas aprobadas en bd-ofertas para que las lecturas consulten datos reales."""
    base = url_base.rstrip("/")
    hdr_emp = {"Authorization": f"Bearer {token_emp}", "Accept": "application/json"}
    hdr_adm = {"Authorization": f"Bearer {token_admin}", "Accept": "application/json"}

    with httpx.Client(timeout=10.0) as cliente:
        r_list = cliente.get(
            f"{base}/api/v1/ofertas",
            params={"page": 1, "size": 20, "estado": "APROBADA"},
            headers={**hdr_emp, "X-Correlation-ID": str(uuid.uuid4())},
        )
        if r_list.status_code != 200:
            raise RuntimeError(f"Error consultando ofertas semilla: HTTP {r_list.status_code} -> {r_list.text[:200]}")
        actuales = int(r_list.json().get("pagina", {}).get("totalElementos", 0))
        if actuales >= minimo:
            print(f"[B3] Ofertas APROBADA disponibles en bd-ofertas: {actuales}.")
            return actuales

        faltantes = minimo - actuales
        creadas = 0
        for idx in range(faltantes):
            titulo, desc, carrera, reqs, ubic, mod = SEMILLAS_OFERTA[idx % len(SEMILLAS_OFERTA)]
            payload = {
                "titulo": f"{titulo} #{actuales + idx + 1}",
                "descripcion": desc,
                "carrera": carrera,
                "requisitos": reqs,
                "ubicacion": ubic,
                "modalidad": mod,
                "fechaCierre": "2027-12-15",
            }
            r_post = cliente.post(
                f"{base}/api/v1/ofertas",
                json=payload,
                headers={**hdr_emp, "X-Correlation-ID": str(uuid.uuid4())},
            )
            if r_post.status_code != 201:
                raise RuntimeError(f"No se pudo crear oferta semilla: HTTP {r_post.status_code} -> {r_post.text[:200]}")
            oferta_id = r_post.json()["id"]
            r_rev = cliente.post(
                f"{base}/api/v1/ofertas/{oferta_id}/revisiones",
                json={"decision": "APROBADA"},
                headers={**hdr_adm, "X-Correlation-ID": str(uuid.uuid4())},
            )
            if r_rev.status_code != 201:
                raise RuntimeError(f"No se pudo aprobar oferta semilla {oferta_id}: HTTP {r_rev.status_code}")
            creadas += 1
        print(f"[B3] Se sembraron y aprobaron {creadas} oferta(s) adicionales (total >= {minimo}).")
        return actuales + creadas


def verificar_reparto_replicas(
    url_base: str, token: str, replicas_esperadas: int, espera_max_s: int = 45
) -> Counter[str]:
    """Comprueba mediante X-Replica-Host que Kong enruta limpio entre las réplicas activas."""
    url = f"{url_base.rstrip('/')}/api/v1/ofertas?page=1&size=20"
    sondeos = max(9, replicas_esperadas * 5)
    limite = time.perf_counter() + espera_max_s
    recarga_intentada = False
    conteo: Counter[str] = Counter()

    with httpx.Client(timeout=10.0) as cliente:
        while True:
            conteo.clear()
            errores_sonda = 0
            for _ in range(sondeos):
                resp = cliente.get(
                    url,
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Accept": "application/json",
                        "X-Correlation-ID": str(uuid.uuid4()),
                    },
                )
                if resp.status_code != 200:
                    errores_sonda += 1
                host = resp.headers.get("X-Replica-Host", "desconocido")
                conteo[host] += 1
            distintas = len([k for k in conteo if k != "desconocido"])
            listo = (
                errores_sonda == 0
                and "desconocido" not in conteo
                and distintas == replicas_esperadas
            )
            if listo:
                break
            if not recarga_intentada:
                recarga_intentada = True
                ejecutar_cmd(["docker", "compose", "exec", "-T", "kong-gateway", "kong", "reload"], check=False)
                time.sleep(2)
                continue
            if time.perf_counter() > limite:
                print(
                    f"[AVISO] Sonda incompleta ({distintas}/{replicas_esperadas} réplicas, "
                    f"errores_sonda={errores_sonda}) en X-Replica-Host: {dict(conteo)}"
                )
                break
            time.sleep(2)

    print(f"[B3] Reparto verificado X-Replica-Host ({replicas_esperadas} esp.): {dict(conteo)}")
    return conteo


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

        headers_base = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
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
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    local_lat.append(dt_ms)
                    local_codigos[str(resp.status_code)] += 1
                    host = resp.headers.get("X-Replica-Host")
                    if host:
                        local_replicas[host] += 1
                    if resp.status_code != 200:
                        local_err += 1
                except Exception as exc:
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    local_lat.append(dt_ms)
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
        lat_s = float(fila["response-time"])
        latencias_ms.append(lat_s * 1000.0)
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
        bin_hey,
        "-n", str(solicitudes),
        "-c", str(concurrencia),
        "-o", "csv",
        "-H", f"Authorization: Bearer {token}",
        "-H", "Accept: application/json",
        url_objetivo,
    ]
    t0 = time.perf_counter()
    res = ejecutar_cmd(cmd, check=True)
    duracion_s = time.perf_counter() - t0
    return parsear_salida_hey_csv(res.stdout, duracion_s, solicitudes)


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
    if set(args.niveles) != {1, 3} and (1 not in args.niveles or 3 not in args.niveles):
        errores.append(f"niveles={args.niveles} debe incluir al menos 1 y 3 réplicas.")

    if errores:
        for err in errores:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print("[OK] Prerrequisitos de B3 verificados:")
    print(f"  - Motor carga  -> {args.motor}")
    print(f"  - Niveles      -> {args.niveles} réplicas")
    print(f"  - Carga/corr.  -> {args.solicitudes} solicitudes, {args.concurrencia} clientes, {args.repeticiones} repeticiones")
    print(f"  - Archivo CSV  -> {args.salida.relative_to(RAIZ) if args.salida.is_relative_to(RAIZ) else args.salida}")
    print(f"  - Columnas     -> {','.join(COLUMNAS_CSV)}")
    return 0


def ejecutar_experimento(args: argparse.Namespace) -> int:
    """Orquesta el experimento completo B3 (1 vs 3 réplicas) y guarda el CSV crudo."""
    if verificar_prerequisitos(args) != 0:
        return 1

    env_vars = cargar_env(ENV_LOCAL)
    puerto_kong = env_vars.get("KONG_HTTP_PORT", "8000")
    url_base = args.url_base or f"http://localhost:{puerto_kong}"
    url_objetivo = f"{url_base.rstrip('/')}/api/v1/ofertas?page=1&size=20"

    if not args.sin_escalar:
        print("[B3] Asegurando servicios base en Docker Compose...")
        ejecutar_cmd(["docker", "compose", "up", "-d"], capturar=False)
        esperar_servicio_saludable("servicio-identidad", 1, espera_max_s=120)
        esperar_servicio_saludable("kong-gateway", 1, espera_max_s=120)

    token_emp = autenticar(
        url_base,
        env_vars["DEMO_EMP_EMAIL"],
        env_vars["DEMO_EMP_INITIAL_SECRET"],
    )
    token_admin = autenticar(
        url_base,
        env_vars["DEMO_ADMIN_EMAIL"],
        env_vars["DEMO_ADMIN_INITIAL_SECRET"],
    )

    verificar_limite_tasa(url_base, token_emp, args.solicitudes, args.ignorar_rate_limit)
    asegurar_ofertas_semilla(url_base, token_emp, token_admin, minimo=5)

    filas: list[dict[str, Any]] = []
    for replicas in args.niveles:
        if not args.sin_escalar:
            escalar_y_esperar_saludables(replicas)
        verificar_reparto_replicas(url_base, token_emp, replicas)

        if args.calentamiento > 0:
            print(f"[B3] Calentamiento ({args.calentamiento} solicitudes descartadas) para {replicas} réplica(s)...")
            ejecutar_carga_httpx(url_objetivo, token_emp, args.calentamiento, min(args.concurrencia, args.calentamiento))

        for rep in range(1, args.repeticiones + 1):
            print(
                f"[B3] Ejecutando replicas={replicas} | repeticion={rep}/{args.repeticiones} "
                f"({args.solicitudes} req, {args.concurrencia} hilos)..."
            )
            if args.motor == "hey":
                res = ejecutar_carga_hey(url_objetivo, token_emp, args.solicitudes, args.concurrencia)
            else:
                res = ejecutar_carga_httpx(url_objetivo, token_emp, args.solicitudes, args.concurrencia)

            marca_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            fila = {
                "repeticion": rep,
                "replicas": replicas,
                "solicitudes_totales": args.solicitudes,
                "concurrencia": args.concurrencia,
                "latencia_media_ms": res["latencia_media_ms"],
                "latencia_p95_ms": res["latencia_p95_ms"],
                "rps": res["rps"],
                "errores_pct": res["errores_pct"],
                "timestamp_utc": marca_utc,
            }
            filas.append(fila)
            print(
                f"     media={res['latencia_media_ms']:.2f} ms | p95={res['latencia_p95_ms']:.2f} ms | "
                f"RPS={res['rps']:.2f} | errores={res['errores_pct']:.2f}% | "
                f"codigos={res['codigos']} | replicas={res['replicas']}"
            )
            if rep < args.repeticiones:
                time.sleep(2)

    escribir_csv_b3(args.salida, filas)
    print(f"\n[B3] Datos crudos guardados en {args.salida} ({len(filas)} filas).")

    if args.restaurar_una_replica and not args.sin_escalar:
        escalar_y_esperar_saludables(1)
    return 0


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Experimento B3 (PE-U2): comparación de escalado horizontal (1 vs 3 réplicas)."
    )
    parser.add_argument("--repeticiones", type=int, default=3, help="Repeticiones por nivel de réplicas (mínimo 3).")
    parser.add_argument("--solicitudes", type=int, default=600, help="Solicitudes totales por corrida (mínimo 500).")
    parser.add_argument("--concurrencia", type=int, default=20, help="Clientes simultáneos por corrida (mínimo 20).")
    parser.add_argument("--niveles", type=int, nargs="+", default=[1, 3], help="Niveles de réplicas a evaluar.")
    parser.add_argument("--calentamiento", type=int, default=30, help="Solicitudes previas de calentamiento descartadas.")
    parser.add_argument("--motor", choices=("httpx", "hey"), default="httpx", help="Motor de carga concurrente.")
    parser.add_argument("--url-base", type=str, default="", help="URL base alternativa (por defecto http://localhost:<KONG_HTTP_PORT>).")
    parser.add_argument("--salida", type=Path, default=CSV_SALIDA, help="Ruta de salida del CSV crudo.")
    parser.add_argument("--sin-escalar", action="store_true", help="No ejecuta comandos docker compose (asume réplicas ya activas).")
    parser.add_argument("--ignorar-rate-limit", action="store_true", help="Continúa aunque Kong tenga un rate-limit menor a las solicitudes.")
    parser.add_argument("--restaurar-una-replica", action="store_true", help="Devuelve servicio-ofertas a 1 réplica al terminar.")
    parser.add_argument("--permitir-prueba-corta", action="store_true", help="Permite valores menores a 500/20/3 solo para pruebas técnicas.")
    parser.add_argument("--verificar", action="store_true", help="Valida configuración y parámetros sin ejecutar Docker ni escribir CSV.")
    return parser


def main() -> int:
    args = construir_parser().parse_args()
    if args.verificar:
        return verificar_prerequisitos(args)
    return ejecutar_experimento(args)


if __name__ == "__main__":
    raise SystemExit(main())
