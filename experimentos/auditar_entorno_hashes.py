#!/usr/bin/env python3
"""Auditoría del entorno experimental e integridad criptográfica SHA-256 (GA-SUM-03 / PE-U2).

Proporciona tres modos de operación sin dependencias externas (solo biblioteca estándar):

1. ``--entorno``: recopila información real del equipo (SO, procesador, RAM en GB,
   Python, Docker, Docker Compose y estado del daemon Docker) sin leer ni exponer
   secretos, tokens ni credenciales de ``.env``.
2. ``--generar-sha256``: calcula huellas SHA-256 mediante lectura binaria únicamente
   para ``b1_multistage.csv``, ``b2_fallos.csv`` y ``b3_escalado.csv``, y escribe
   ``data/SHA256SUMS`` en formato estándar (dos espacios entre hash y nombre relativo).
   No genera el manifiesto si falta algún CSV ni sobrescribe un manifiesto existente
   sin autorización explícita (``--forzar``).
3. ``--verificar-sha256``: comprueba que ``SHA256SUMS`` contenga exactamente los
   tres CSV oficiales y reporta ``OK``, ``ERROR`` o ``FALTANTE`` para cada archivo
   con códigos de salida deterministas para automatización.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Configurar salida UTF-8 en CMD de Windows cuando sea posible.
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

RAIZ_REPO = Path(__file__).resolve().parent.parent

ARCHIVOS_CSV_OFICIALES = (
    "b1_multistage.csv",
    "b2_fallos.csv",
    "b3_escalado.csv",
)

PATRON_LINEA_SHA256 = re.compile(r"^([0-9a-fA-F]{64})  (.+)$")
TAMANO_BLOQUE_LECTURA = 65536


# ==============================================================================
# Modo --entorno: inspección real y segura (cero lectura de .env o secretos)
# ==============================================================================


def obtener_procesador() -> str:
    """Obtiene el nombre legible del procesador y el número de núcleos lógicos."""
    nombre = ""
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as clave:
                valor, _ = winreg.QueryValueEx(clave, "ProcessorNameString")
                nombre = str(valor).strip()
        except Exception:
            nombre = ""
    elif platform.system() == "Linux":
        try:
            for linea in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
                if linea.lower().startswith("model name") and ":" in linea:
                    nombre = linea.split(":", 1)[1].strip()
                    break
        except Exception:
            nombre = ""

    if not nombre:
        nombre = platform.processor().strip() or platform.machine() or "Desconocido"

    nucleos = os.cpu_count()
    return f"{nombre} ({nucleos} núcleos lógicos)" if nucleos else nombre


def obtener_ram_total_gb() -> float | None:
    """Devuelve la memoria RAM física total del equipo en GiB (GB binarios)."""
    sistema = platform.system()
    if sistema == "Windows":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            estado = MEMORYSTATUSEX()
            estado.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado)):
                return estado.ullTotalPhys / (1024 ** 3)
        except Exception:
            return None
    elif sistema == "Linux":
        try:
            for linea in Path("/proc/meminfo").read_text(encoding="utf-8", errors="ignore").splitlines():
                if linea.startswith("MemTotal:"):
                    kb = int(linea.split()[1])
                    return kb / (1024 ** 2)
        except Exception:
            return None
    elif sistema == "Darwin":
        try:
            proc = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip().isdigit():
                return int(proc.stdout.strip()) / (1024 ** 3)
        except Exception:
            return None
    return None


def _ejecutar_comando_seguro(comando: list[str], timeout: int = 10) -> tuple[bool, int | None, str]:
    """Ejecuta un comando de consulta de versión sin lanzar excepciones no controladas."""
    try:
        proc = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        salida = (proc.stdout or "").strip() or (proc.stderr or "").strip()
        primera_linea = salida.splitlines()[0].strip() if salida else ""
        return proc.returncode == 0, proc.returncode, primera_linea
    except FileNotFoundError:
        return False, None, "No instalado o no disponible en PATH"
    except subprocess.TimeoutExpired:
        return False, None, f"Tiempo de espera agotado ({timeout} s)"
    except Exception as exc:
        return False, None, f"No disponible ({type(exc).__name__})"


def recopilar_entorno() -> dict[str, Any]:
    """Recopila el inventario real del equipo sin leer ni exponer secretos."""
    ram_gb = obtener_ram_total_gb()
    ok_docker, _, ver_docker = _ejecutar_comando_seguro(["docker", "--version"])
    ok_compose, _, ver_compose = _ejecutar_comando_seguro(["docker", "compose", "version"])

    if not ok_docker:
        estado_daemon = "No verificable (CLI de Docker no disponible)"
    else:
        ok_info, _, msg_info = _ejecutar_comando_seguro(
            ["docker", "info", "--format", "Activo (Server {{.ServerVersion}}, OS {{.OperatingSystem}})"]
        )
        if ok_info and msg_info:
            estado_daemon = msg_info
        else:
            estado_daemon = (
                "Detenido o inaccesible (inicie Docker Desktop / el daemon de Docker antes de ejecutar experimentos)"
            )

    return {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sistema_operativo": f"{platform.system()} {platform.release()} ({platform.platform()})",
        "procesador": obtener_procesador(),
        "ram_total_gb": f"{ram_gb:.2f} GB" if ram_gb is not None else "No determinada",
        "python": f"{platform.python_version()} ({platform.architecture()[0]})",
        "docker": ver_docker if ok_docker else f"No disponible ({ver_docker})",
        "docker_compose": ver_compose if ok_compose else f"No disponible ({ver_compose})",
        "docker_daemon": estado_daemon,
    }


def imprimir_entorno() -> int:
    """Imprime la auditoría del entorno y retorna código 0 incluso si el daemon Docker está detenido."""
    info = recopilar_entorno()
    print("=== Auditoría del entorno de ejecución (GA-SUM-03 / PE-U2) ===")
    print(f"Fecha UTC          : {info['timestamp_utc']}")
    print(f"Sistema operativo  : {info['sistema_operativo']}")
    print(f"Procesador         : {info['procesador']}")
    print(f"Memoria RAM total  : {info['ram_total_gb']}")
    print(f"Python             : {info['python']}")
    print(f"Docker             : {info['docker']}")
    print(f"Docker Compose     : {info['docker_compose']}")
    print(f"Daemon de Docker   : {info['docker_daemon']}")
    print("Nota de seguridad  : no se leyó .env ni se expusieron credenciales, tokens o variables secretas.")
    return 0


# ==============================================================================
# Modos --generar-sha256 y --verificar-sha256
# ==============================================================================


def calcular_sha256_archivo(ruta: Path) -> str:
    """Calcula el resumen SHA-256 hexadecimal en minúsculas mediante lectura binaria."""
    digest = hashlib.sha256()
    with ruta.open("rb") as archivo:
        while True:
            bloque = archivo.read(TAMANO_BLOQUE_LECTURA)
            if not bloque:
                break
            digest.update(bloque)
    return digest.hexdigest()


def generar_manifiesto_sha256(data_dir: Path, ruta_manifiesto: Path, *, forzar: bool = False) -> int:
    """Genera data/SHA256SUMS exclusivamente para los tres CSV oficiales si todos existen."""
    faltantes = [nombre for nombre in ARCHIVOS_CSV_OFICIALES if not (data_dir / nombre).is_file()]
    if faltantes:
        print(
            "[DETENIDO] No se generó SHA256SUMS porque faltan archivos CSV experimentales obligatorios:",
            file=sys.stderr,
        )
        for nombre in faltantes:
            print(f"  - FALTANTE: {data_dir / nombre}", file=sys.stderr)
        return 2

    if ruta_manifiesto.exists() and not forzar:
        print(
            f"[DETENIDO] El manifiesto ya existe en {ruta_manifiesto}. "
            "No se sobrescribe silenciosamente; ejecute con --forzar solo si cuenta con autorización explícita.",
            file=sys.stderr,
        )
        return 3

    lineas: list[str] = []
    for nombre in ARCHIVOS_CSV_OFICIALES:
        ruta_csv = data_dir / nombre
        huella = calcular_sha256_archivo(ruta_csv)
        # Formato estándar GNU sha256sum: <hash><dos espacios><nombre_relativo>
        lineas.append(f"{huella}  {nombre}")

    ruta_manifiesto.parent.mkdir(parents=True, exist_ok=True)
    ruta_manifiesto.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")

    print(f"[OK] Manifiesto SHA-256 generado en {ruta_manifiesto}:")
    for linea in lineas:
        print(f"  {linea}")
    return 0


def parsear_manifiesto_sha256(ruta_manifiesto: Path) -> tuple[dict[str, str], list[str]]:
    """Lee y valida estrictamente el formato y cobertura exacta de SHA256SUMS."""
    errores: list[str] = []
    entradas: dict[str, str] = {}

    contenido = ruta_manifiesto.read_text(encoding="utf-8")
    lineas_no_vacias = [
        (idx, linea.rstrip("\r\n"))
        for idx, linea in enumerate(contenido.splitlines(), start=1)
        if linea.strip()
    ]
    if not lineas_no_vacias:
        return {}, ["El manifiesto SHA256SUMS está vacío."]

    for num_linea, linea in lineas_no_vacias:
        coincidencia = PATRON_LINEA_SHA256.match(linea)
        if not coincidencia:
            errores.append(
                f"Línea {num_linea}: formato inválido (se requieren 64 dígitos hexadecimales, "
                f"dos espacios y el nombre relativo): '{linea}'."
            )
            continue
        huella = coincidencia.group(1).lower()
        nombre_rel = coincidencia.group(2)
        if nombre_rel in entradas:
            errores.append(f"Línea {num_linea}: archivo duplicado en SHA256SUMS: '{nombre_rel}'.")
            continue
        entradas[nombre_rel] = huella

    esperados = set(ARCHIVOS_CSV_OFICIALES)
    encontrados = set(entradas.keys())
    faltantes = sorted(esperados - encontrados)
    sobrantes = sorted(encontrados - esperados)
    if faltantes:
        errores.append(f"El manifiesto SHA256SUMS omite CSV oficiales obligatorios: {faltantes}.")
    if sobrantes:
        errores.append(f"El manifiesto SHA256SUMS contiene entradas no permitidas: {sobrantes}.")

    return entradas, errores


def verificar_manifiesto_sha256(data_dir: Path, ruta_manifiesto: Path) -> int:
    """Verifica la integridad de los tres CSV oficiales contra SHA256SUMS."""
    if not ruta_manifiesto.is_file():
        print(f"[FALTANTE] No existe el manifiesto SHA-256: {ruta_manifiesto}", file=sys.stderr)
        return 2

    entradas, errores_manifiesto = parsear_manifiesto_sha256(ruta_manifiesto)
    if errores_manifiesto:
        print(f"[ERROR] El manifiesto {ruta_manifiesto} no cumple el formato o cobertura exacta:", file=sys.stderr)
        for err in errores_manifiesto:
            print(f"  - {err}", file=sys.stderr)
        return 1

    hubo_error = False
    hubo_faltante = False

    print(f"=== Verificación de integridad SHA-256 ({ruta_manifiesto}) ===")
    for nombre in ARCHIVOS_CSV_OFICIALES:
        ruta_csv = data_dir / nombre
        hash_esperado = entradas[nombre]
        if not ruta_csv.is_file():
            hubo_faltante = True
            print(f"  [FALTANTE] {nombre}: no existe en {data_dir}")
            continue
        hash_actual = calcular_sha256_archivo(ruta_csv)
        if hash_actual == hash_esperado:
            print(f"  [OK]       {nombre}: {hash_actual}")
        else:
            hubo_error = True
            print(
                f"  [ERROR]    {nombre}: archivo modificado "
                f"(esperado={hash_esperado[:12]}..., actual={hash_actual[:12]}...)"
            )

    if hubo_error:
        print("\n[ERROR] Se detectaron modificaciones no autorizadas en al menos un CSV.", file=sys.stderr)
        return 1
    if hubo_faltante:
        print("\n[FALTANTE] Falta al menos uno de los tres CSV oficiales para completar la verificación.", file=sys.stderr)
        return 2

    print("\n[OK] Integridad verificada: los 3 archivos CSV coinciden exactamente con SHA256SUMS.")
    return 0


# ==============================================================================
# Interfaz de línea de comandos (CLI)
# ==============================================================================


def construir_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI con los modos --entorno, --generar-sha256 y --verificar-sha256."""
    parser = argparse.ArgumentParser(
        prog="auditar_entorno_hashes.py",
        description=(
            "Audita el entorno real de ejecución y gestiona la integridad criptográfica SHA-256 "
            "de los tres CSV oficiales de GA-SUM-03 / PE-U2."
        ),
    )
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--entorno",
        action="store_true",
        help="Muestra SO, procesador, RAM en GB, Python, Docker, Docker Compose y estado del daemon.",
    )
    grupo.add_argument(
        "--generar-sha256",
        action="store_true",
        help="Genera data/SHA256SUMS exclusivamente para b1_multistage.csv, b2_fallos.csv y b3_escalado.csv.",
    )
    grupo.add_argument(
        "--verificar-sha256",
        action="store_true",
        help="Verifica los tres CSV oficiales contra data/SHA256SUMS e informa OK, ERROR o FALTANTE.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=RAIZ_REPO / "data",
        help="Directorio que contiene los CSV experimentales (por defecto: <repo>/data).",
    )
    parser.add_argument(
        "--manifiesto",
        type=Path,
        default=None,
        help="Ruta alternativa del archivo SHA256SUMS (por defecto: <data-dir>/SHA256SUMS).",
    )
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Autoriza explícitamente regenerar un manifiesto SHA256SUMS existente.",
    )
    return parser


def ejecutar(argv: list[str] | None = None) -> int:
    """Ejecuta el modo solicitado retornando código de salida apto para automatización."""
    parser = construir_parser()
    args = parser.parse_args(argv)
    ruta_manifiesto = args.manifiesto if args.manifiesto is not None else (args.data_dir / "SHA256SUMS")

    if args.entorno:
        return imprimir_entorno()
    if args.generar_sha256:
        return generar_manifiesto_sha256(args.data_dir, ruta_manifiesto, forzar=args.forzar)
    if args.verificar_sha256:
        return verificar_manifiesto_sha256(args.data_dir, ruta_manifiesto)
    return 1


if __name__ == "__main__":
    sys.exit(ejecutar())
