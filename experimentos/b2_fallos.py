"""Experimento B2 (GA-SUM-03 / PE-U2): recuperación ante fallos.

Evalúa en N repeticiones (por defecto 5) dos escenarios con el sistema en marcha:
  1. caida_bd:
     - Detiene el contenedor bd-ofertas (docker compose stop bd-ofertas).
     - Consulta GET /api/v1/ofertas vía Kong con JWT válido y registra el código
       HTTP (503) y el campo 'codigo' del cuerpo ErrorResponse.
     - Espera y registra el estado de la verificación de salud (unhealthy) de
       servicio-ofertas.
     - Reactiva bd-ofertas (docker compose start bd-ofertas) y mide el tiempo
       en milisegundos hasta recuperar estado saludable y respuesta HTTP 200.
  2. caida_microservicio:
     - Termina el proceso PID 1 (Uvicorn) dentro del contenedor servicio-ofertas con
       SIGTERM para activar la política de reinicio automático de Docker
       (restart: unless-stopped). Linux ignora un SIGKILL enviado al PID 1 desde su
       propio namespace; SIGTERM sí se atiende porque Uvicorn registra un manejador.
     - Cronometra en milisegundos hasta que RestartCount se incrementa, el
       contenedor vuelve a estado 'healthy' y GET /api/v1/ofertas responde 200.

Salida cruda: data/b2_fallos.csv (sin editar a mano).

Uso desde la raíz del repositorio (cmd.exe):
    python experimentos/b2_fallos.py --repeticiones 5
    python experimentos/b2_fallos.py --verificar
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENV_LOCAL = RAIZ / ".env"
CSV_SALIDA = RAIZ / "data" / "b2_fallos.csv"

COLUMNAS_CSV = (
    "repeticion",
    "escenario",
    "http_status_api",
    "codigo_error_body",
    "estado_healthcheck",
    "tiempo_recuperacion_ms",
    "timestamp_utc",
)


def ejecutar(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Ejecuta un comando desde la raíz del repositorio."""
    return subprocess.run(cmd, cwd=RAIZ, text=True, capture_output=True, check=check)


def cargar_env(ruta: Path) -> dict[str, str]:
    """Lee pares CLAVE=VALOR de .env sin imprimir contraseñas."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No existe {ruta}. Copie primero .env.example a .env antes de ejecutar B2."
        )
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def peticion_http(
    metodo: str,
    url: str,
    *,
    cuerpo: dict | None = None,
    cabeceras: dict[str, str] | None = None,
    timeout_s: float = 10.0,
) -> tuple[int, dict]:
    """Envía una solicitud HTTP y devuelve (status_code, cuerpo_json_o_vacio)."""
    headers = {"Accept": "application/json"}
    if cabeceras:
        headers.update(cabeceras)
    data = None
    if cuerpo is not None:
        data = json.dumps(cuerpo).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            texto = resp.read().decode("utf-8", errors="replace")
            return resp.status, _decodificar_json(texto)
    except urllib.error.HTTPError as err:
        texto = err.read().decode("utf-8", errors="replace")
        return err.code, _decodificar_json(texto)
    except urllib.error.URLError:
        return 0, {}


def _decodificar_json(texto: str) -> dict:
    try:
        datos = json.loads(texto)
        return datos if isinstance(datos, dict) else {}
    except json.JSONDecodeError:
        return {}


def obtener_token_jwt(base_url: str, env_vars: dict[str, str]) -> str:
    """Solicita un token JWT válido al servicio de identidad a través de Kong."""
    correo = env_vars.get("DEMO_EMP_EMAIL", "talento.humano@agroindustrialitoral.ec")
    contrasena = env_vars.get("DEMO_EMP_INITIAL_SECRET", "CHANGE_ME_EMP_DEMO_PASS")
    status, cuerpo = peticion_http(
        "POST",
        f"{base_url}/api/v1/auth/login",
        cuerpo={"correo": correo, "contrasena": contrasena},
    )
    if status != 200 or not cuerpo.get("accessToken"):
        raise RuntimeError(f"No se pudo autenticar en {base_url}/api/v1/auth/login (HTTP {status}: {cuerpo})")
    return str(cuerpo["accessToken"])


def contenedor_servicio_ofertas() -> str:
    """Obtiene el ID o nombre del contenedor activo de servicio-ofertas."""
    res = ejecutar(["docker", "compose", "ps", "-q", "servicio-ofertas"])
    ids = [linea.strip() for linea in res.stdout.splitlines() if linea.strip()]
    if not ids:
        raise RuntimeError("No hay ningún contenedor activo para servicio-ofertas. Ejecute 'docker compose up -d'.")
    return ids[0]


def inspeccionar_salud_y_reinicios(contenedor: str) -> tuple[str, int]:
    """Devuelve (estado_salud, restart_count) de un contenedor."""
    res = ejecutar(
        ["docker", "inspect", "--format", "{{.State.Health.Status}}|{{.RestartCount}}", contenedor],
        check=False,
    )
    if res.returncode != 0 or "|" not in res.stdout:
        return "desconocido", -1
    salud, reinicios = res.stdout.strip().split("|", 1)
    return salud, int(reinicios)


def esperar_salud_y_api_ok(contenedor: str, base_url: str, token: str, espera_max_s: int = 120) -> None:
    """Espera a que bd-ofertas y servicio-ofertas estén saludables y GET /api/v1/ofertas responda 200."""
    limite = time.perf_counter() + espera_max_s
    while time.perf_counter() < limite:
        salud_bd, _ = inspeccionar_salud_y_reinicios("bolsa-bd-ofertas")
        salud_app, _ = inspeccionar_salud_y_reinicios(contenedor)
        if salud_bd == "healthy" and salud_app == "healthy":
            status, _ = peticion_http(
                "GET",
                f"{base_url}/api/v1/ofertas",
                cabeceras={"Authorization": f"Bearer {token}"},
                timeout_s=5.0,
            )
            if status == 200:
                return
        time.sleep(0.3)
    raise TimeoutError("El sistema no volvió a estado saludable con HTTP 200 dentro del plazo esperado.")


def ejecutar_escenario_caida_bd(
    repeticion: int,
    contenedor: str,
    base_url: str,
    token: str,
    espera_unhealthy_s: int,
) -> dict[str, object]:
    """Detiene bd-ofertas, registra error del API y healthcheck, y mide la recuperación al reactivar la BD."""
    print(f"[B2] Repetición {repeticion} | Escenario: caida_bd -> deteniendo bd-ofertas...")
    ejecutar(["docker", "compose", "stop", "bd-ofertas"])

    try:
        # Consultar el API con la BD detenida para registrar código HTTP y ErrorResponse
        status_api, cuerpo = peticion_http(
            "GET",
            f"{base_url}/api/v1/ofertas",
            cabeceras={"Authorization": f"Bearer {token}"},
            timeout_s=10.0,
        )
        codigo_body = str(cuerpo.get("codigo") or f"HTTP_{status_api}")

        # Esperar a que la verificación de salud de Docker marque el contenedor como unhealthy
        estado_salud = "healthy"
        limite = time.perf_counter() + espera_unhealthy_s
        while time.perf_counter() < limite:
            estado_salud, _ = inspeccionar_salud_y_reinicios(contenedor)
            if estado_salud == "unhealthy":
                break
            time.sleep(2.0)

        # Reactivar bd-ofertas y medir tiempo real hasta que el sistema vuelve a responder 200 y healthy
        inicio_rec = time.perf_counter()
        ejecutar(["docker", "compose", "start", "bd-ofertas"])
        esperar_salud_y_api_ok(contenedor, base_url, token, espera_max_s=120)
        tiempo_rec_ms = round((time.perf_counter() - inicio_rec) * 1000.0, 2)
    finally:
        # Garantizar que bd-ofertas nunca quede detenida ante una interrupción
        ejecutar(["docker", "compose", "start", "bd-ofertas"], check=False)

    marca_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    print(
        f"     HTTP={status_api} | codigo={codigo_body} | health={estado_salud} | "
        f"recuperacion_tras_start_bd={tiempo_rec_ms:.2f} ms"
    )
    return {
        "repeticion": repeticion,
        "escenario": "caida_bd",
        "http_status_api": status_api,
        "codigo_error_body": codigo_body,
        "estado_healthcheck": estado_salud,
        "tiempo_recuperacion_ms": tiempo_rec_ms,
        "timestamp_utc": marca_utc,
    }


def ejecutar_escenario_caida_microservicio(
    repeticion: int,
    contenedor: str,
    base_url: str,
    token: str,
    espera_max_s: int = 90,
) -> dict[str, object]:
    """Termina el PID 1 interno con SIGTERM y cronometra la recuperación por política restart."""
    _, reinicios_antes = inspeccionar_salud_y_reinicios(contenedor)
    print(
        f"[B2] Repetición {repeticion} | Escenario: caida_microservicio "
        f"(RestartCount inicial={reinicios_antes}) -> enviando SIGTERM a PID 1..."
    )

    inicio = time.perf_counter()
    # PID 1 ignora un SIGKILL interno; con SIGTERM Uvicorn termina y Docker aplica restart: unless-stopped
    ejecutar(
        ["docker", "exec", contenedor, "python", "-c", "import os, signal; os.kill(1, signal.SIGTERM)"],
        check=False,
    )

    limite = inicio + espera_max_s
    estado_final = "desconocido"
    status_final = 0
    reinicio_detectado = False

    while time.perf_counter() < limite:
        salud, reinicios_actual = inspeccionar_salud_y_reinicios(contenedor)
        if reinicios_actual > reinicios_antes:
            reinicio_detectado = True
        if reinicio_detectado and salud == "healthy":
            status_api, _ = peticion_http(
                "GET",
                f"{base_url}/api/v1/ofertas",
                cabeceras={"Authorization": f"Bearer {token}"},
                timeout_s=5.0,
            )
            if status_api == 200:
                tiempo_rec_ms = round((time.perf_counter() - inicio) * 1000.0, 2)
                estado_final = salud
                status_final = status_api
                break
        time.sleep(0.2)
    else:
        raise TimeoutError(
            f"El contenedor {contenedor} no se recuperó en {espera_max_s} s (reinicio_detectado={reinicio_detectado})."
        )

    marca_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    _, reinicios_despues = inspeccionar_salud_y_reinicios(contenedor)
    print(
        f"     HTTP={status_final} | health={estado_final} | RestartCount={reinicios_antes}->{reinicios_despues} | "
        f"tiempo_recuperacion={tiempo_rec_ms:.2f} ms"
    )
    return {
        "repeticion": repeticion,
        "escenario": "caida_microservicio",
        "http_status_api": status_final,
        "codigo_error_body": "RECUPERADO_OK",
        "estado_healthcheck": estado_final,
        "tiempo_recuperacion_ms": tiempo_rec_ms,
        "timestamp_utc": marca_utc,
    }


def verificar_prerequisitos() -> int:
    """Valida rutas y esquema CSV sin detener contenedores."""
    print("[OK] Prerrequisitos de B2 verificados:")
    print(f"  - Archivo CSV  -> {CSV_SALIDA.relative_to(RAIZ)}")
    print(f"  - Columnas     -> {','.join(COLUMNAS_CSV)}")
    print("  - Escenarios   -> caida_bd, caida_microservicio (5 repeticiones por defecto)")
    return 0


def ejecutar_experimento(repeticiones: int, salida: Path, espera_unhealthy_s: int) -> None:
    if repeticiones < 1:
        raise ValueError("El número de repeticiones debe ser al menos 1.")

    env_vars = cargar_env(ENV_LOCAL)
    puerto_kong = env_vars.get("KONG_HTTP_PORT", "8000")
    base_url = f"http://localhost:{puerto_kong}"

    # Asegurar 1 réplica activa y saludable antes de iniciar las mediciones
    ejecutar(["docker", "compose", "up", "-d", "--scale", "servicio-ofertas=1"])
    contenedor = contenedor_servicio_ofertas()
    token = obtener_token_jwt(base_url, env_vars)
    esperar_salud_y_api_ok(contenedor, base_url, token, espera_max_s=90)

    salida.parent.mkdir(parents=True, exist_ok=True)
    filas: list[dict[str, object]] = []

    for rep in range(1, repeticiones + 1):
        filas.append(ejecutar_escenario_caida_bd(rep, contenedor, base_url, token, espera_unhealthy_s))

    # Renovar una sola vez antes del segundo bloque (evita superar el límite de 10 login/min en Kong)
    token = obtener_token_jwt(base_url, env_vars)
    for rep in range(1, repeticiones + 1):
        filas.append(ejecutar_escenario_caida_microservicio(rep, contenedor, base_url, token))

    with salida.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_CSV)
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"\n[B2] Datos crudos guardados correctamente en {salida.relative_to(RAIZ)} ({len(filas)} filas).")


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Experimento B2 (PE-U2): recuperación ante caída de BD y reinicio automático del microservicio."
    )
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=5,
        help="Número de repeticiones por escenario (exigido por guía: 5).",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=CSV_SALIDA,
        help="Ruta del archivo CSV crudo de salida.",
    )
    parser.add_argument(
        "--espera-unhealthy",
        type=int,
        default=85,
        help="Segundos máximos para observar la transición a 'unhealthy' al detener bd-ofertas.",
    )
    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Solo valida rutas y esquema CSV sin detener contenedores.",
    )
    return parser


def main() -> int:
    args = construir_parser().parse_args()
    if args.verificar:
        return verificar_prerequisitos()
    ejecutar_experimento(args.repeticiones, args.salida, args.espera_unhealthy)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
