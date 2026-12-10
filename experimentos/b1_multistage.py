"""Experimento B1 (GA-SUM-03 / PE-U2): efecto de la construcción en varias etapas.

Compara para el microservicio principal (servicio-ofertas):
  1. Variante de una sola etapa  (src/servicio_ofertas/Dockerfile.single)
  2. Variante en varias etapas   (src/servicio_ofertas/Dockerfile)

Para cada variante ejecuta N repeticiones (por defecto 3) y mide:
  - Tamaño final de la imagen en MB (docker image inspect).
  - Tiempo de construcción sin caché (--no-cache) en segundos.
  - Tiempo de construcción con caché tras modificar una línea inocua en app.py
    (el archivo se restaura íntegramente al finalizar cada corrida).
  - Tiempo de arranque real hasta que la verificación de salud del contenedor
    pasa a estado 'healthy' conectado a bd-ofertas, rabbitmq y vol_jwt_keys.

Salida cruda: data/b1_multistage.csv (sin editar a mano).

Uso desde la raíz del repositorio (cmd.exe):
    python experimentos/b1_multistage.py --repeticiones 3
    python experimentos/b1_multistage.py --verificar
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
APP_OFERTAS = RAIZ / "src" / "servicio_ofertas" / "app.py"
ENV_LOCAL = RAIZ / ".env"
CSV_SALIDA = RAIZ / "data" / "b1_multistage.csv"

COLUMNAS_CSV = (
    "repeticion",
    "variante",
    "tamano_mb",
    "tiempo_build_sin_cache_s",
    "tiempo_build_con_cache_s",
    "tiempo_arranque_healthy_s",
    "timestamp_utc",
)

VARIANTES = (
    ("single-stage", RAIZ / "src" / "servicio_ofertas" / "Dockerfile.single", "bolsa-ofertas:b1-unaetapa"),
    ("multi-stage", RAIZ / "src" / "servicio_ofertas" / "Dockerfile", "bolsa-ofertas:b1-multietapa"),
)


def ejecutar(cmd: list[str], *, capturar: bool = True, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Ejecuta un subproceso desde la raíz del repositorio."""
    return subprocess.run(
        cmd,
        cwd=RAIZ,
        text=True,
        capture_output=capturar,
        check=check,
    )


def cargar_env(ruta: Path) -> dict[str, str]:
    """Lee pares CLAVE=VALOR de .env sin exponer secretos por pantalla."""
    if not ruta.exists():
        raise FileNotFoundError(
            f"No existe {ruta}. Copie primero .env.example a .env antes de ejecutar B1."
        )
    valores: dict[str, str] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        valores[clave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def asegurar_dependencias_base(espera_max_s: int = 120) -> tuple[str, str, str]:
    """Levanta dependencias mínimas (bd-ofertas, rabbitmq, servicio-identidad) y descubre redes y volumen JWT."""
    dependencias = ("bd-ofertas", "rabbitmq", "servicio-identidad")
    print("[B1] Asegurando dependencias base en Docker Compose:", ", ".join(dependencias))
    ejecutar(["docker", "compose", "up", "-d", *dependencias], capturar=False)

    contenedores_base = ("bolsa-bd-ofertas", "bolsa-rabbitmq", "bolsa-servicio-identidad")
    limite = time.perf_counter() + espera_max_s
    while True:
        estados = {}
        for nombre in contenedores_base:
            res = ejecutar(
                ["docker", "inspect", "--format", "{{.State.Health.Status}}", nombre],
                check=False,
            )
            estados[nombre] = res.stdout.strip() if res.returncode == 0 else "ausente"
        if all(est == "healthy" for est in estados.values()):
            break
        if time.perf_counter() > limite:
            raise TimeoutError(f"Dependencias base no alcanzaron estado saludable: {estados}")
        time.sleep(2)

    red_db = _primera_red("bolsa-bd-ofertas", sufijo="net_db_ofertas")
    red_srv = _primera_red("bolsa-rabbitmq", sufijo="net_servicios")
    vol_jwt = _nombre_volumen_montado("bolsa-servicio-identidad", "/var/run/bolsa-secrets")
    print(f"[B1] Infraestructura lista -> redes=({red_srv}, {red_db}), volumen_jwt={vol_jwt}")
    return red_srv, red_db, vol_jwt


def _primera_red(contenedor: str, sufijo: str) -> str:
    res = ejecutar(["docker", "inspect", "--format", "{{json .NetworkSettings.Networks}}", contenedor])
    redes = json.loads(res.stdout)
    for nombre in redes:
        if nombre.endswith(sufijo):
            return nombre
    return next(iter(redes))


def _nombre_volumen_montado(contenedor: str, destino: str) -> str:
    res = ejecutar(["docker", "inspect", "--format", "{{json .Mounts}}", contenedor])
    montajes = json.loads(res.stdout)
    for montaje in montajes:
        if montaje.get("Destination") == destino and montaje.get("Name"):
            return montaje["Name"]
    raise RuntimeError(f"No se encontró el volumen montado en {destino} dentro de {contenedor}.")


def medir_construccion(dockerfile: Path, etiqueta: str, *, sin_cache: bool) -> float:
    """Construye la imagen Docker y devuelve la duración en segundos."""
    cmd = ["docker", "build", "-f", str(dockerfile.relative_to(RAIZ)), "-t", etiqueta]
    if sin_cache:
        cmd.append("--no-cache")
    cmd.append(".")
    inicio = time.perf_counter()
    ejecutar(cmd, capturar=True)
    return round(time.perf_counter() - inicio, 3)


def obtener_tamano_mb(etiqueta: str) -> float:
    """Consulta el tamaño exacto de la imagen en MiB mediante docker image inspect."""
    res = ejecutar(["docker", "image", "inspect", "--format", "{{.Size}}", etiqueta])
    tamano_bytes = int(res.stdout.strip())
    return round(tamano_bytes / (1024 * 1024), 2)


def medir_build_con_cambio_de_una_linea(dockerfile: Path, etiqueta: str, marca: str) -> float:
    """Agrega un comentario de una línea al final de app.py, reconstruye con caché y restaura app.py."""
    original = APP_OFERTAS.read_bytes()
    try:
        separador = b"" if original.endswith(b"\n") else b"\n"
        APP_OFERTAS.write_bytes(original + separador + f"# marca-cache-b1: {marca}\n".encode("utf-8"))
        return medir_construccion(dockerfile, etiqueta, sin_cache=False)
    finally:
        APP_OFERTAS.write_bytes(original)


def medir_arranque_healthy(
    etiqueta: str,
    nombre_contenedor: str,
    env_vars: dict[str, str],
    red_srv: str,
    red_db: str,
    vol_jwt: str,
    intervalo_salud_s: int,
    espera_max_s: int = 90,
) -> float:
    """Arranca un contenedor limpio con la imagen medida y cronometra hasta estado 'healthy'."""
    ejecutar(["docker", "rm", "-f", nombre_contenedor], check=False)

    pares_entorno = {
        "APP_ENV": env_vars.get("APP_ENV", "development"),
        "LOG_LEVEL": env_vars.get("LOG_LEVEL", "INFO"),
        "CORRELATION_HEADER": env_vars.get("CORRELATION_HEADER", "X-Correlation-ID"),
        "OFERTAS_DB_HOST": "bd-ofertas",
        "OFERTAS_DB_PORT": "5432",
        "OFERTAS_DB_NAME": env_vars["OFERTAS_DB_NAME"],
        "OFERTAS_DB_USER": env_vars["OFERTAS_DB_USER"],
        "OFERTAS_DB_PASSWORD": env_vars["OFERTAS_DB_PASSWORD"],
        "JWT_ISSUER": env_vars["JWT_ISSUER"],
        "JWT_AUDIENCE": env_vars["JWT_AUDIENCE"],
        "JWT_PUBLIC_KEY_PATH": env_vars.get("JWT_PUBLIC_KEY_PATH", "/var/run/bolsa-secrets/jwt_public.pem"),
        "RABBITMQ_HOST": env_vars.get("RABBITMQ_HOST", "rabbitmq"),
        "RABBITMQ_AMQP_PORT": env_vars.get("RABBITMQ_AMQP_PORT", "5672"),
        "RABBITMQ_DEFAULT_USER": env_vars["RABBITMQ_DEFAULT_USER"],
        "RABBITMQ_DEFAULT_PASS": env_vars["RABBITMQ_DEFAULT_PASS"],
        "RABBITMQ_EXCHANGE": env_vars.get("RABBITMQ_EXCHANGE", "bolsa.eventos"),
    }

    cmd_create = [
        "docker",
        "create",
        "--name",
        nombre_contenedor,
        "--network",
        red_srv,
        "-v",
        f"{vol_jwt}:/var/run/bolsa-secrets:ro",
    ]
    if intervalo_salud_s > 0:
        cmd_create.extend(
            [
                f"--health-interval={intervalo_salud_s}s",
                "--health-timeout=3s",
                "--health-retries=30",
                "--health-start-period=1s",
            ]
        )
    for clave, valor in pares_entorno.items():
        cmd_create.extend(["-e", f"{clave}={valor}"])
    cmd_create.append(etiqueta)

    try:
        ejecutar(cmd_create)
        ejecutar(["docker", "network", "connect", red_db, nombre_contenedor])

        inicio = time.perf_counter()
        ejecutar(["docker", "start", nombre_contenedor])
        limite = inicio + espera_max_s

        while True:
            res = ejecutar(
                ["docker", "inspect", "--format", "{{.State.Status}}|{{.State.Health.Status}}", nombre_contenedor]
            )
            estado_proc, estado_salud = res.stdout.strip().split("|", 1)
            if estado_salud == "healthy":
                return round(time.perf_counter() - inicio, 3)
            if estado_proc in ("exited", "dead"):
                logs = ejecutar(["docker", "logs", "--tail", "30", nombre_contenedor], check=False)
                raise RuntimeError(
                    f"El contenedor {nombre_contenedor} terminó antes de quedar saludable:\n{logs.stdout}\n{logs.stderr}"
                )
            if time.perf_counter() > limite:
                raise TimeoutError(
                    f"Tiempo límite excedido esperando estado 'healthy' para {nombre_contenedor} (último: {estado_salud})."
                )
            time.sleep(0.2)
    finally:
        ejecutar(["docker", "rm", "-f", nombre_contenedor], check=False)


def verificar_prerequisitos() -> int:
    """Comprueba existencia de Dockerfiles, código objetivo y formato de salida sin ejecutar contenedores."""
    errores: list[str] = []
    for variante, ruta_df, _ in VARIANTES:
        if not ruta_df.exists():
            errores.append(f"Falta Dockerfile para {variante}: {ruta_df}")
    if not APP_OFERTAS.exists():
        errores.append(f"Falta archivo objetivo para prueba de caché: {APP_OFERTAS}")
    if errores:
        for err in errores:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1
    print("[OK] Prerrequisitos de B1 verificados:")
    for variante, ruta_df, etiqueta in VARIANTES:
        print(f"  - {variante:12s} -> {ruta_df.relative_to(RAIZ)} ({etiqueta})")
    print(f"  - Archivo CSV  -> {CSV_SALIDA.relative_to(RAIZ)}")
    print(f"  - Columnas     -> {','.join(COLUMNAS_CSV)}")
    return 0


def ejecutar_experimento(repeticiones: int, salida: Path, intervalo_salud_s: int) -> None:
    if repeticiones < 1:
        raise ValueError("El número de repeticiones debe ser al menos 1.")

    env_vars = cargar_env(ENV_LOCAL)
    red_srv, red_db, vol_jwt = asegurar_dependencias_base()
    salida.parent.mkdir(parents=True, exist_ok=True)

    filas: list[dict[str, object]] = []
    for variante, dockerfile, etiqueta in VARIANTES:
        for rep in range(1, repeticiones + 1):
            print(f"\n[B1] Variante={variante} | Repetición {rep}/{repeticiones}")
            t_sin_cache = medir_construccion(dockerfile, etiqueta, sin_cache=True)
            tamano_mb = obtener_tamano_mb(etiqueta)
            t_con_cache = medir_build_con_cambio_de_una_linea(
                dockerfile, etiqueta, f"{variante}-r{rep}-{int(time.time())}"
            )
            t_arranque = medir_arranque_healthy(
                etiqueta=etiqueta,
                nombre_contenedor=f"b1-sonda-{variante}-r{rep}",
                env_vars=env_vars,
                red_srv=red_srv,
                red_db=red_db,
                vol_jwt=vol_jwt,
                intervalo_salud_s=intervalo_salud_s,
            )
            marca_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            fila = {
                "repeticion": rep,
                "variante": variante,
                "tamano_mb": tamano_mb,
                "tiempo_build_sin_cache_s": t_sin_cache,
                "tiempo_build_con_cache_s": t_con_cache,
                "tiempo_arranque_healthy_s": t_arranque,
                "timestamp_utc": marca_utc,
            }
            filas.append(fila)
            print(
                f"     tamaño={tamano_mb:.2f} MB | sin_cache={t_sin_cache:.2f} s | "
                f"con_cache={t_con_cache:.2f} s | arranque_healthy={t_arranque:.2f} s"
            )

    with salida.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_CSV)
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"\n[B1] Datos crudos guardados correctamente en {salida.relative_to(RAIZ)} ({len(filas)} filas).")


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Experimento B1 (PE-U2): comparación entre imagen de una etapa y de varias etapas."
    )
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=3,
        help="Número de repeticiones por variante (mínimo exigido: 3).",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=CSV_SALIDA,
        help="Ruta del archivo CSV crudo de salida.",
    )
    parser.add_argument(
        "--intervalo-salud",
        type=int,
        default=1,
        help="Intervalo en segundos para muestrear el HEALTHCHECK de la imagen (0 conserva el del Dockerfile).",
    )
    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Solo valida rutas de Dockerfiles y esquema CSV sin lanzar construcciones Docker.",
    )
    return parser


def main() -> int:
    args = construir_parser().parse_args()
    if args.verificar:
        return verificar_prerequisitos()
    ejecutar_experimento(args.repeticiones, args.salida, args.intervalo_salud)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
