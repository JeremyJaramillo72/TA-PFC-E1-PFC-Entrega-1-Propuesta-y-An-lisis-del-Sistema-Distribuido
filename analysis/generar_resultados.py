#!/usr/bin/env python3
"""Procesamiento estadístico, tablas LaTeX y gráficos reproducibles para GA-SUM-03 / PE-U2.

Procesa de forma determinista los tres archivos CSV oficiales del proyecto
Bolsa de Empleos para Graduados UTEQ (microservicio ``servicio-ofertas``):

- B1: ``data/b1_multistage.csv``
- B2: ``data/b2_fallos.csv``
- B3: ``data/b3_escalado.csv``

Características principales:
- Validación estricta de encabezados, tipos de datos, NaN/Inf, negativos,
  duplicados y número mínimo de repeticiones antes de escribir salidas.
- Distinción explícita entre valores no aplicables (``NA``/``N/A`` donde aplica
  en B2) frente a mediciones faltantes o inválidas.
- No sobrescribe ni modifica jamás los CSV crudos.
- No genera resultados aparentemente completos si falla alguna validación.
- Genera tablas LaTeX (``booktabs``) en ``docs/tablas/`` y gráficos en
  ``analysis/`` con copias en ``docs/figuras/`` (PNG a 300 dpi y PDF vectorial).
"""

from __future__ import annotations

import argparse
import csv
import math
import shutil
import statistics
import sys
from collections import Counter, defaultdict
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

ENCABEZADOS_B1 = [
    "repeticion",
    "variante",
    "tamano_mb",
    "tiempo_build_sin_cache_s",
    "tiempo_build_con_cache_s",
    "tiempo_arranque_healthy_s",
    "timestamp_utc",
]

ENCABEZADOS_B2 = [
    "repeticion",
    "escenario",
    "http_status_api",
    "codigo_error_body",
    "estado_healthcheck",
    "tiempo_recuperacion_ms",
    "timestamp_utc",
]

ENCABEZADOS_B3 = [
    "repeticion",
    "replicas",
    "solicitudes_totales",
    "concurrencia",
    "latencia_media_ms",
    "latencia_p95_ms",
    "rps",
    "errores_pct",
    "timestamp_utc",
]

TOKENS_NO_APLICABLE = {"na", "n/a", "no_aplica", "no aplica"}


class ErrorValidacionCSV(ValueError):
    """Error acumulado de validación de esquema o contenido en un CSV."""

    def __init__(self, archivo: Path, errores: list[str], advertencias: list[str] | None = None):
        self.archivo = archivo
        self.errores = errores
        self.advertencias = advertencias or []
        resumen = f"Validación fallida en {archivo}: " + "; ".join(errores)
        super().__init__(resumen)


class ErrorArchivoAusente(FileNotFoundError):
    """Indica que un CSV experimental requerido aún no existe en disco."""


# ==============================================================================
# Utilidades estadísticas, de formato y de validación
# ==============================================================================


def escapar_latex(texto: Any) -> str:
    """Escapa caracteres especiales de LaTeX para evitar errores de compilación."""
    s = str(texto)
    reemplazos = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    for origen, destino in reemplazos:
        s = s.replace(origen, destino)
    return s


def es_no_aplicable(valor: str) -> bool:
    """Retorna True si el texto declara explícitamente un valor no aplicable."""
    return valor.strip().lower() in TOKENS_NO_APLICABLE


def parsear_entero_positivo(valor: str, campo: str, fila: int, *, minimo: int = 1) -> int:
    """Convierte una cadena en entero verificando cota mínima."""
    limpio = valor.strip()
    if not limpio:
        raise ValueError(f"Fila {fila}: campo '{campo}' vacío (medición faltante).")
    if es_no_aplicable(limpio):
        raise ValueError(f"Fila {fila}: campo '{campo}' marcado como no aplicable, pero es obligatorio.")
    try:
        numero = int(limpio)
    except ValueError as exc:
        raise ValueError(f"Fila {fila}: campo '{campo}'='{limpio}' no es un entero válido.") from exc
    if numero < minimo:
        raise ValueError(f"Fila {fila}: campo '{campo}'={numero} es menor que el mínimo permitido ({minimo}).")
    return numero


def parsear_flotante(
    valor: str,
    campo: str,
    fila: int,
    *,
    permitir_cero: bool = True,
    permitir_na: bool = False,
    maximo: float | None = None,
) -> float | None:
    """Convierte una cadena en float validando NaN, Inf, negativos y rangos."""
    limpio = valor.strip()
    if not limpio:
        raise ValueError(f"Fila {fila}: campo '{campo}' vacío (medición faltante).")
    if es_no_aplicable(limpio):
        if permitir_na:
            return None
        raise ValueError(f"Fila {fila}: campo '{campo}' marcado como no aplicable ('{limpio}'), pero es obligatorio.")
    try:
        numero = float(limpio)
    except ValueError as exc:
        raise ValueError(f"Fila {fila}: campo '{campo}'='{limpio}' no es un número válido.") from exc
    if math.isnan(numero) or math.isinf(numero):
        raise ValueError(f"Fila {fila}: campo '{campo}' contiene valor no finito ('{limpio}').")
    if permitir_cero:
        if numero < 0.0:
            raise ValueError(f"Fila {fila}: campo '{campo}'={numero} no puede ser negativo.")
    else:
        if numero <= 0.0:
            raise ValueError(f"Fila {fila}: campo '{campo}'={numero} debe ser estrictamente positivo.")
    if maximo is not None and numero > maximo:
        raise ValueError(f"Fila {fila}: campo '{campo}'={numero} supera el máximo permitido ({maximo}).")
    return numero


def validar_timestamp_utc(valor: str, fila: int) -> str:
    """Valida presencia y formato mínimo ISO-8601 UTC (p. ej. 2026-12-10T15:00:00Z)."""
    limpio = valor.strip()
    if not limpio:
        raise ValueError(f"Fila {fila}: campo 'timestamp_utc' vacío.")
    if "T" not in limpio or len(limpio) < 19:
        raise ValueError(
            f"Fila {fila}: 'timestamp_utc'='{limpio}' no parece un sello ISO-8601 UTC válido."
        )
    return limpio


def calcular_estadisticos(valores: list[float]) -> dict[str, Any]:
    """Calcula n, media y desviación estándar muestral (n - 1)."""
    n = len(valores)
    if n == 0:
        return {"n": 0, "media": None, "de": None, "min": None, "max": None}
    media = statistics.mean(valores)
    de = statistics.stdev(valores) if n >= 2 else 0.0
    return {
        "n": n,
        "media": media,
        "de": de,
        "min": min(valores),
        "max": max(valores),
    }


def calcular_reduccion_pct(base: float | None, optimizado: float | None) -> float | None:
    """Calcula ((base - optimizado) / base) * 100 evitando divisiones por cero."""
    if base is None or optimizado is None or base == 0.0:
        return None
    if not (math.isfinite(base) and math.isfinite(optimizado)):
        return None
    return ((base - optimizado) / base) * 100.0


def calcular_incremento_pct(base: float | None, nuevo: float | None) -> float | None:
    """Calcula ((nuevo - base) / base) * 100 evitando divisiones por cero."""
    if base is None or nuevo is None or base == 0.0:
        return None
    if not (math.isfinite(base) and math.isfinite(nuevo)):
        return None
    return ((nuevo - base) / base) * 100.0


def formatear_media_de(est: dict[str, Any], decimales: int = 2) -> str:
    """Formatea media ± desviación estándar para LaTeX o consola."""
    if est["n"] == 0 or est["media"] is None:
        return "N/A"
    if est["n"] == 1:
        return f"{est['media']:.{decimales}f} (n=1)"
    return f"{est['media']:.{decimales}f} $\\pm$ {est['de']:.{decimales}f}"


def formatear_pct(valor: float | None, decimales: int = 2, *, con_signo: bool = False) -> str:
    """Formatea un porcentaje escapado para LaTeX o retorna N/A si no es calculable."""
    if valor is None or not math.isfinite(valor):
        return "N/A"
    formato = f"{{:+.{decimales}f}}" if con_signo else f"{{:.{decimales}f}}"
    return formato.format(valor) + r"\,\%"


def leer_csv_estricto(ruta: Path, encabezados_esperados: list[str]) -> list[tuple[int, dict[str, str]]]:
    """Lee un CSV verificando existencia, no vaciedad y encabezados exactos."""
    if not ruta.exists():
        raise ErrorArchivoAusente(f"No existe el archivo experimental requerido: {ruta}")
    if ruta.stat().st_size == 0:
        raise ErrorValidacionCSV(ruta, ["El archivo CSV está vacío (0 bytes)."])

    with ruta.open("r", encoding="utf-8-sig", newline="") as manejador:
        lector = csv.DictReader(manejador)
        if lector.fieldnames is None:
            raise ErrorValidacionCSV(ruta, ["El archivo CSV no contiene fila de encabezados."])
        encabezados_reales = [col.strip() for col in lector.fieldnames]
        if encabezados_reales != encabezados_esperados:
            faltantes = [c for c in encabezados_esperados if c not in encabezados_reales]
            sobrantes = [c for c in encabezados_reales if c not in encabezados_esperados]
            detalle = [
                f"Encabezados incorrectos. Esperado: {encabezados_esperados}. Encontrado: {encabezados_reales}."
            ]
            if faltantes:
                detalle.append(f"Columnas faltantes: {faltantes}.")
            if sobrantes:
                detalle.append(f"Columnas no reconocidas: {sobrantes}.")
            raise ErrorValidacionCSV(ruta, detalle)

        filas: list[tuple[int, dict[str, str]]] = []
        errores_estructura: list[str] = []
        for indice_fila, fila in enumerate(lector, start=2):
            if None in fila:
                errores_estructura.append(f"Fila {indice_fila}: contiene más columnas que el encabezado.")
                continue
            if any(v is None for v in fila.values()):
                errores_estructura.append(f"Fila {indice_fila}: contiene menos columnas que el encabezado.")
                continue
            # Ignorar líneas completamente en blanco al final del archivo.
            if all(not v.strip() for v in fila.values()):
                continue
            filas.append((indice_fila, {k.strip(): v for k, v in fila.items()}))

    if errores_estructura:
        raise ErrorValidacionCSV(ruta, errores_estructura)
    if not filas:
        raise ErrorValidacionCSV(ruta, ["El archivo CSV contiene encabezados pero ninguna fila de datos."])
    return filas


# ==============================================================================
# Procesamiento B1: data/b1_multistage.csv
# ==============================================================================


def _clasificar_variante_b1(nombre: str) -> str:
    """Identifica si una etiqueta de variante corresponde a single-stage o multi-stage."""
    norm = nombre.strip().lower().replace("_", "-").replace(" ", "-")
    if "single" in norm or "una-etapa" in norm or norm == "una":
        return "single"
    if "multi" in norm or "varias-etapas" in norm:
        return "multi"
    return "otra"


def procesar_b1(ruta: Path) -> dict[str, Any]:
    """Valida y resume el experimento B1 (construcción single-stage vs multi-stage)."""
    filas_crudas = leer_csv_estricto(ruta, ENCABEZADOS_B1)
    errores: list[str] = []
    advertencias: list[str] = []
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    claves_vistas: set[tuple[str, int]] = set()

    for num_fila, fila in filas_crudas:
        try:
            rep = parsear_entero_positivo(fila["repeticion"], "repeticion", num_fila, minimo=1)
            variante = fila["variante"].strip()
            if not variante:
                raise ValueError(f"Fila {num_fila}: campo 'variante' vacío.")
            tamano_mb = parsear_flotante(fila["tamano_mb"], "tamano_mb", num_fila, permitir_cero=False)
            t_sin = parsear_flotante(
                fila["tiempo_build_sin_cache_s"], "tiempo_build_sin_cache_s", num_fila, permitir_cero=False
            )
            t_con = parsear_flotante(
                fila["tiempo_build_con_cache_s"], "tiempo_build_con_cache_s", num_fila, permitir_cero=True
            )
            t_healthy = parsear_flotante(
                fila["tiempo_arranque_healthy_s"], "tiempo_arranque_healthy_s", num_fila, permitir_cero=True
            )
            ts = validar_timestamp_utc(fila["timestamp_utc"], num_fila)
        except ValueError as exc:
            errores.append(str(exc))
            continue

        clave_dup = (variante.lower(), rep)
        if clave_dup in claves_vistas:
            errores.append(f"Fila {num_fila}: repetición duplicada para variante='{variante}', repeticion={rep}.")
            continue
        claves_vistas.add(clave_dup)

        grupos[variante].append(
            {
                "repeticion": rep,
                "variante": variante,
                "tamano_mb": tamano_mb,
                "tiempo_build_sin_cache_s": t_sin,
                "tiempo_build_con_cache_s": t_con,
                "tiempo_arranque_healthy_s": t_healthy,
                "timestamp_utc": ts,
            }
        )

    if len(grupos) < 2:
        errores.append(f"B1 requiere al menos 2 variantes para comparar (encontradas: {list(grupos.keys())}).")

    resumen_variantes: dict[str, dict[str, Any]] = {}
    for variante, registros in sorted(grupos.items()):
        if len(registros) < 3:
            errores.append(
                f"Variante '{variante}' tiene {len(registros)} repeticiones; el mínimo requerido en B1 es 3."
            )
        est_tam = calcular_estadisticos([r["tamano_mb"] for r in registros])
        est_sin = calcular_estadisticos([r["tiempo_build_sin_cache_s"] for r in registros])
        est_con = calcular_estadisticos([r["tiempo_build_con_cache_s"] for r in registros])
        est_hlth = calcular_estadisticos([r["tiempo_arranque_healthy_s"] for r in registros])
        red_cache = calcular_reduccion_pct(est_sin["media"], est_con["media"])
        if red_cache is None:
            advertencias.append(
                f"B1 ({variante}): no se pudo calcular la reducción por caché por denominador cero."
            )
        resumen_variantes[variante] = {
            "tipo": _clasificar_variante_b1(variante),
            "n": len(registros),
            "tamano_mb": est_tam,
            "tiempo_build_sin_cache_s": est_sin,
            "tiempo_build_con_cache_s": est_con,
            "tiempo_arranque_healthy_s": est_hlth,
            "reduccion_cache_pct": red_cache,
        }

    tipos_single = [v for v, d in resumen_variantes.items() if d["tipo"] == "single"]
    tipos_multi = [v for v, d in resumen_variantes.items() if d["tipo"] == "multi"]
    tipos_otros = [v for v, d in resumen_variantes.items() if d["tipo"] == "otra"]

    if len(tipos_single) != 1:
        errores.append(
            "B1 exige exactamente una variante 'single-stage' (p. ej. single, single-stage, una_etapa); "
            f"encontradas: {tipos_single}."
        )
    if len(tipos_multi) != 1:
        errores.append(
            "B1 exige exactamente una variante 'multi-stage' (p. ej. multi, multi-stage, varias_etapas); "
            f"encontradas: {tipos_multi}."
        )
    if tipos_otros:
        errores.append(
            f"B1 contiene variantes no reconocidas como single-stage ni multi-stage: {tipos_otros}."
        )

    if errores:
        raise ErrorValidacionCSV(ruta, errores, advertencias)

    var_single = tipos_single[0]
    var_multi = tipos_multi[0]
    reduccion_tamano_pct = calcular_reduccion_pct(
        resumen_variantes[var_single]["tamano_mb"]["media"],
        resumen_variantes[var_multi]["tamano_mb"]["media"],
    )
    comparacion_etiqueta = f"{var_single} vs {var_multi}"

    return {
        "experimento": "B1",
        "archivo": str(ruta),
        "variantes": resumen_variantes,
        "variante_single": var_single,
        "variante_multi": var_multi,
        "comparacion_etiqueta": comparacion_etiqueta,
        "reduccion_tamano_pct": reduccion_tamano_pct,
        "advertencias": advertencias,
        "nota_validez": (
            "Las variantes comparan python:3.12.8-bookworm (single) frente a "
            "python:3.12.8-slim-bookworm (multi); la reducción de tamaño refleja el efecto "
            "combinado de la imagen base slim y del multi-stage build."
        ),
    }


# ==============================================================================
# Procesamiento B2: data/b2_fallos.csv
# ==============================================================================


def _clasificar_escenario_b2(nombre: str) -> str:
    """Identifica a cuál de los dos escenarios obligatorios de B2 corresponde una etiqueta."""
    norm = nombre.strip().lower().replace("-", "_").replace(" ", "_")
    tokens_bd = ("bd", "db", "postgres", "base_datos", "503")
    tokens_proceso = ("kill", "sigkill", "proceso", "muerte", "restart", "reinicio", "crash", "pid", "servicio")
    es_bd = any(t in norm for t in tokens_bd)
    es_proc = any(t in norm for t in tokens_proceso)
    if es_bd and not es_proc:
        return "caida_bd"
    if es_proc and not es_bd:
        return "muerte_proceso"
    if es_bd and es_proc:
        # Desempate si menciona explícitamente kill/sigkill/proceso/muerte/restart
        if any(t in norm for t in ("kill", "sigkill", "proceso", "muerte", "restart", "reinicio", "crash", "pid")):
            return "muerte_proceso"
        return "caida_bd"
    return "otro"


def procesar_b2(ruta: Path) -> dict[str, Any]:
    """Valida y resume el experimento B2 (inyección de fallos y recuperación)."""
    filas_crudas = leer_csv_estricto(ruta, ENCABEZADOS_B2)
    errores: list[str] = []
    advertencias: list[str] = []
    grupos: dict[str, list[dict[str, Any]]] = defaultdict(list)
    claves_vistas: set[tuple[str, int]] = set()

    for num_fila, fila in filas_crudas:
        try:
            rep = parsear_entero_positivo(fila["repeticion"], "repeticion", num_fila, minimo=1)
            escenario = fila["escenario"].strip()
            if not escenario:
                raise ValueError(f"Fila {num_fila}: campo 'escenario' vacío.")

            http_raw = fila["http_status_api"].strip()
            if not http_raw:
                raise ValueError(f"Fila {num_fila}: campo 'http_status_api' vacío (medición faltante).")
            if es_no_aplicable(http_raw):
                http_status: int | None = None
            else:
                http_status = parsear_entero_positivo(http_raw, "http_status_api", num_fila, minimo=100)
                if http_status > 599:
                    raise ValueError(
                        f"Fila {num_fila}: 'http_status_api'={http_status} fuera del rango HTTP 100-599."
                    )

            codigo_raw = fila["codigo_error_body"].strip()
            if not codigo_raw:
                raise ValueError(f"Fila {num_fila}: campo 'codigo_error_body' vacío (use 'NA' si no aplica).")
            codigo_error = "NA" if es_no_aplicable(codigo_raw) else codigo_raw

            health_raw = fila["estado_healthcheck"].strip()
            if not health_raw:
                raise ValueError(f"Fila {num_fila}: campo 'estado_healthcheck' vacío.")
            estado_health = "NA" if es_no_aplicable(health_raw) else health_raw

            tiempo_rec = parsear_flotante(
                fila["tiempo_recuperacion_ms"],
                "tiempo_recuperacion_ms",
                num_fila,
                permitir_cero=True,
                permitir_na=True,
            )
            ts = validar_timestamp_utc(fila["timestamp_utc"], num_fila)
        except ValueError as exc:
            errores.append(str(exc))
            continue

        clave_dup = (escenario.lower(), rep)
        if clave_dup in claves_vistas:
            errores.append(f"Fila {num_fila}: repetición duplicada para escenario='{escenario}', repeticion={rep}.")
            continue
        claves_vistas.add(clave_dup)

        grupos[escenario].append(
            {
                "repeticion": rep,
                "escenario": escenario,
                "http_status_api": http_status,
                "codigo_error_body": codigo_error,
                "estado_healthcheck": estado_health,
                "tiempo_recuperacion_ms": tiempo_rec,
                "timestamp_utc": ts,
            }
        )

    if len(grupos) < 2:
        errores.append(
            "B2 exige la presencia de los dos escenarios obligatorios (detención de bd-ofertas y muerte abrupta "
            f"del proceso principal); escenarios encontrados: {list(grupos.keys())}."
        )

    resumen_escenarios: dict[str, dict[str, Any]] = {}
    tipos_escenario: dict[str, list[str]] = defaultdict(list)
    for escenario, registros in sorted(grupos.items()):
        if len(registros) < 5:
            errores.append(
                f"Escenario '{escenario}' tiene {len(registros)} repeticiones; B2 exige al menos 5 por escenario."
            )
        tipo_esc = _clasificar_escenario_b2(escenario)
        tipos_escenario[tipo_esc].append(escenario)

        tiempos_validos = [r["tiempo_recuperacion_ms"] for r in registros if r["tiempo_recuperacion_ms"] is not None]
        n_na_tiempo = len(registros) - len(tiempos_validos)
        est_rec = calcular_estadisticos(tiempos_validos)

        freq_http = Counter("NA" if r["http_status_api"] is None else str(r["http_status_api"]) for r in registros)
        freq_cod = Counter(r["codigo_error_body"] for r in registros)
        freq_health = Counter(r["estado_healthcheck"] for r in registros)

        resumen_escenarios[escenario] = {
            "tipo": tipo_esc,
            "n_total": len(registros),
            "n_tiempo_valido": len(tiempos_validos),
            "n_tiempo_na": n_na_tiempo,
            "tiempo_recuperacion_ms": est_rec,
            "frecuencias_http": dict(sorted(freq_http.items())),
            "frecuencias_codigo_error": dict(sorted(freq_cod.items())),
            "frecuencias_healthcheck": dict(sorted(freq_health.items())),
        }

    if len(grupos) >= 2:
        if not tipos_escenario["caida_bd"]:
            errores.append(
                "B2 no contiene un escenario identificable de detención de bd-ofertas "
                f"(escenarios encontrados: {sorted(grupos.keys())})."
            )
        if not tipos_escenario["muerte_proceso"]:
            errores.append(
                "B2 no contiene un escenario identificable de muerte abrupta / reinicio del proceso principal "
                f"(escenarios encontrados: {sorted(grupos.keys())})."
            )

    if errores:
        raise ErrorValidacionCSV(ruta, errores, advertencias)

    advertencias.append(
        "B2: 'tiempo_recuperacion_ms' mide recuperación y NO debe confundirse con la latencia de respuesta HTTP 503. "
        "Verificar el umbral <= 2,5 s y el esquema completo ErrorResponse de H2 requiere evidencia HTTP complementaria."
    )

    return {
        "experimento": "B2",
        "archivo": str(ruta),
        "escenarios": resumen_escenarios,
        "advertencias": advertencias,
        "nota_h2": (
            "Los datos de data/b2_fallos.csv no sustituyen los registros HTTP fechados necesarios "
            "para comprobar la latencia <= 2,5 s de HTTP 503 ni todos los campos de ErrorResponse."
        ),
    }


# ==============================================================================
# Procesamiento B3: data/b3_escalado.csv
# ==============================================================================


def procesar_b3(ruta: Path) -> dict[str, Any]:
    """Valida y resume el experimento B3 (escalado horizontal 1 vs 3 réplicas)."""
    filas_crudas = leer_csv_estricto(ruta, ENCABEZADOS_B3)
    errores: list[str] = []
    advertencias: list[str] = []
    grupos: dict[int, list[dict[str, Any]]] = defaultdict(list)
    claves_vistas: set[tuple[int, int]] = set()
    solicitudes_distintas_600: set[int] = set()
    concurrencia_distinta_20: set[int] = set()

    for num_fila, fila in filas_crudas:
        try:
            rep = parsear_entero_positivo(fila["repeticion"], "repeticion", num_fila, minimo=1)
            replicas = parsear_entero_positivo(fila["replicas"], "replicas", num_fila, minimo=1)
            solicitudes = parsear_entero_positivo(fila["solicitudes_totales"], "solicitudes_totales", num_fila, minimo=1)
            concurrencia = parsear_entero_positivo(fila["concurrencia"], "concurrencia", num_fila, minimo=1)
            lat_media = parsear_flotante(fila["latencia_media_ms"], "latencia_media_ms", num_fila, permitir_cero=False)
            lat_p95 = parsear_flotante(fila["latencia_p95_ms"], "latencia_p95_ms", num_fila, permitir_cero=False)
            rps = parsear_flotante(fila["rps"], "rps", num_fila, permitir_cero=False)
            err_pct = parsear_flotante(
                fila["errores_pct"], "errores_pct", num_fila, permitir_cero=True, maximo=100.0
            )
            ts = validar_timestamp_utc(fila["timestamp_utc"], num_fila)
        except ValueError as exc:
            errores.append(str(exc))
            continue

        if solicitudes < 500:
            errores.append(
                f"Fila {num_fila}: 'solicitudes_totales'={solicitudes} es inferior al mínimo requerido de 500."
            )
        elif solicitudes != 600:
            solicitudes_distintas_600.add(solicitudes)

        if concurrencia < 20:
            errores.append(
                f"Fila {num_fila}: 'concurrencia'={concurrencia} es inferior al mínimo requerido de 20 clientes."
            )
        elif concurrencia != 20:
            concurrencia_distinta_20.add(concurrencia)

        clave_dup = (replicas, rep)
        if clave_dup in claves_vistas:
            errores.append(f"Fila {num_fila}: repetición duplicada para replicas={replicas}, repeticion={rep}.")
            continue
        claves_vistas.add(clave_dup)

        grupos[replicas].append(
            {
                "repeticion": rep,
                "replicas": replicas,
                "solicitudes_totales": solicitudes,
                "concurrencia": concurrencia,
                "latencia_media_ms": lat_media,
                "latencia_p95_ms": lat_p95,
                "rps": rps,
                "errores_pct": err_pct,
                "timestamp_utc": ts,
            }
        )

    if 1 not in grupos or 3 not in grupos:
        errores.append(
            f"B3 requiere mediciones para 1 y 3 réplicas (niveles encontrados: {sorted(grupos.keys())})."
        )

    resumen_replicas: dict[int, dict[str, Any]] = {}
    for replicas, registros in sorted(grupos.items()):
        if len(registros) < 3:
            errores.append(
                f"Nivel replicas={replicas} tiene {len(registros)} repeticiones; el mínimo requerido en B3 es 3."
            )
        resumen_replicas[replicas] = {
            "n": len(registros),
            "solicitudes_totales": sorted({r["solicitudes_totales"] for r in registros}),
            "concurrencia": sorted({r["concurrencia"] for r in registros}),
            "latencia_media_ms": calcular_estadisticos([r["latencia_media_ms"] for r in registros]),
            "media_latencia_p95_ms": calcular_estadisticos([r["latencia_p95_ms"] for r in registros]),
            "rps": calcular_estadisticos([r["rps"] for r in registros]),
            "errores_pct": calcular_estadisticos([r["errores_pct"] for r in registros]),
        }

    if errores:
        raise ErrorValidacionCSV(ruta, errores, advertencias)

    if solicitudes_distintas_600:
        advertencias.append(
            f"B3: se detectaron corridas con solicitudes_totales={sorted(solicitudes_distintas_600)}, "
            "diferente de las 600 solicitudes previstas en H3 (cumple el mínimo de 500)."
        )
    if concurrencia_distinta_20:
        advertencias.append(
            f"B3: se detectaron corridas con concurrencia={sorted(concurrencia_distinta_20)}, "
            "diferente de los 20 clientes simultáneos previstos en el protocolo de H3."
        )

    r1 = resumen_replicas[1]
    r3 = resumen_replicas[3]
    red_lat_media = calcular_reduccion_pct(r1["latencia_media_ms"]["media"], r3["latencia_media_ms"]["media"])
    red_p95 = calcular_reduccion_pct(r1["media_latencia_p95_ms"]["media"], r3["media_latencia_p95_ms"]["media"])
    inc_rps = calcular_incremento_pct(r1["rps"]["media"], r3["rps"]["media"])
    delta_errores_pp = r3["errores_pct"]["media"] - r1["errores_pct"]["media"]

    advertencias.append(
        "B3: la métrica p95 corresponde a la media de los p95 de cada repetición (no a un percentil global de todas "
        "las solicitudes), y 'errores_pct' no debe interpretarse como errores exclusivamente HTTP 5xx sin desglose."
    )

    return {
        "experimento": "B3",
        "archivo": str(ruta),
        "niveles": resumen_replicas,
        "reduccion_latencia_media_pct": red_lat_media,
        "reduccion_p95_pct": red_p95,
        "incremento_rps_pct": inc_rps,
        "delta_errores_pp": delta_errores_pp,
        "advertencias": advertencias,
    }


# ==============================================================================
# Generación de tablas LaTeX (booktabs)
# ==============================================================================


def _formatear_frecuencias_latex(freq: dict[str, int]) -> str:
    """Convierte un diccionario de frecuencias en texto compacto seguro para LaTeX."""
    return ", ".join(f"{escapar_latex(k)} ({v})" for k, v in freq.items())


def generar_tabla_b1_tex(res: dict[str, Any], destino: Path) -> None:
    """Escribe docs/tablas/tabla_b1.tex con booktabs y media ± DE."""
    lineas = [
        "% Generado automáticamente por analysis/generar_resultados.py (no editar manualmente)",
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Resultados del experimento B1: tamaño de imagen, tiempos de construcción y arranque saludable (media $\pm$ desviación estándar muestral).}",
        r"\label{tab:resultados-b1}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{l c c c c c c}",
        r"\toprule",
        r"\textbf{Variante} & \textbf{$n$} & \textbf{Tamaño (MB)} & \textbf{Sin caché (s)} & \textbf{Con caché (s)} & \textbf{Ahorro caché} & \textbf{Arranque (s)} \\",
        r"\midrule",
    ]
    for variante, datos in res["variantes"].items():
        lineas.append(
            f"{escapar_latex(variante)} & {datos['n']} & "
            f"{formatear_media_de(datos['tamano_mb'])} & "
            f"{formatear_media_de(datos['tiempo_build_sin_cache_s'])} & "
            f"{formatear_media_de(datos['tiempo_build_con_cache_s'])} & "
            f"{formatear_pct(datos['reduccion_cache_pct'])} & "
            f"{formatear_media_de(datos['tiempo_arranque_healthy_s'])} \\\\"
        )

    lineas.append(r"\midrule")
    etiqueta_cmp = escapar_latex(res["comparacion_etiqueta"] or "Comparación entre variantes")
    lineas.append(
        r"\multicolumn{7}{l}{\textbf{Reducción de tamaño ("
        + etiqueta_cmp
        + r"):} "
        + formatear_pct(res["reduccion_tamano_pct"])
        + r"} \\"
    )
    lineas.append(
        r"\multicolumn{7}{p{0.96\textwidth}}{\scriptsize\textit{Nota de validez:} "
        + escapar_latex(res["nota_validez"])
        + r"} \\"
    )
    lineas.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas), encoding="utf-8")


def generar_tabla_b2_tex(res: dict[str, Any], destino: Path) -> None:
    """Escribe docs/tablas/tabla_b2.tex con frecuencias y tiempos de recuperación."""
    lineas = [
        "% Generado automáticamente por analysis/generar_resultados.py (no editar manualmente)",
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Resultados del experimento B2: respuestas de la API, estados de salud y tiempos de recuperación por escenario (media $\pm$ desviación estándar muestral).}",
        r"\label{tab:resultados-b2}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabularx}{\textwidth}{>{\raggedright\arraybackslash}p{2.6cm} c >{\raggedright\arraybackslash}p{2.0cm} >{\raggedright\arraybackslash}X >{\raggedright\arraybackslash}p{2.3cm} >{\raggedright\arraybackslash}p{2.6cm}}",
        r"\toprule",
        r"\textbf{Escenario} & \textbf{$n$} & \textbf{HTTP API} & \textbf{Código de error} & \textbf{Healthcheck} & \textbf{Recuperación (ms)} \\",
        r"\midrule",
    ]
    for escenario, datos in res["escenarios"].items():
        if datos["n_tiempo_valido"] > 0:
            rec_str = formatear_media_de(datos["tiempo_recuperacion_ms"])
            if datos["n_tiempo_na"] > 0:
                rec_str += f" ($n_{{\\text{{vál}}}}={datos['n_tiempo_valido']}$)"
        else:
            rec_str = f"No aplica ($n_{{\\text{{NA}}}}={datos['n_tiempo_na']}$)"

        lineas.append(
            f"{escapar_latex(escenario)} & {datos['n_total']} & "
            f"{_formatear_frecuencias_latex(datos['frecuencias_http'])} & "
            f"{_formatear_frecuencias_latex(datos['frecuencias_codigo_error'])} & "
            f"{_formatear_frecuencias_latex(datos['frecuencias_healthcheck'])} & "
            f"{rec_str} \\\\"
        )

    lineas.append(r"\midrule")
    lineas.append(
        r"\multicolumn{6}{p{0.96\textwidth}}{\scriptsize\textit{Nota metodológica:} "
        + escapar_latex(res["nota_h2"])
        + r"} \\"
    )
    lineas.extend([r"\bottomrule", r"\end{tabularx}", r"\end{table}", ""])
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas), encoding="utf-8")


def generar_tabla_b3_tex(res: dict[str, Any], destino: Path) -> None:
    """Escribe docs/tablas/tabla_b3.tex comparando 1 vs 3 réplicas."""
    lineas = [
        "% Generado automáticamente por analysis/generar_resultados.py (no editar manualmente)",
        r"\begin{table}[htbp]",
        r"\centering",
        r"\caption{Resultados del experimento B3: escalado horizontal de 1 a 3 réplicas detrás de Kong (media $\pm$ desviación estándar muestral por repetición).}",
        r"\label{tab:resultados-b3}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{c c c c c c c}",
        r"\toprule",
        r"\textbf{Réplicas} & \textbf{$n$} & \textbf{Solicitudes / Conc.} & \textbf{Latencia media (ms)} & \textbf{Media $p95$ rep. (ms)} & \textbf{RPS} & \textbf{Errores (\%)} \\",
        r"\midrule",
    ]
    for replicas, datos in res["niveles"].items():
        sol_str = "/".join(str(s) for s in datos["solicitudes_totales"])
        conc_str = "/".join(str(c) for c in datos["concurrencia"])
        lineas.append(
            f"{replicas} & {datos['n']} & {sol_str} / {conc_str} & "
            f"{formatear_media_de(datos['latencia_media_ms'])} & "
            f"{formatear_media_de(datos['media_latencia_p95_ms'])} & "
            f"{formatear_media_de(datos['rps'])} & "
            f"{formatear_media_de(datos['errores_pct'])} \\\\"
        )

    delta_pp = f"{res['delta_errores_pp']:+.2f}~pp"
    lineas.extend(
        [
            r"\midrule",
            (
                r"\multicolumn{7}{l}{\textbf{Variación (1 $\to$ 3 réplicas):} "
                r"reducción latencia media = "
                + formatear_pct(res["reduccion_latencia_media_pct"])
                + r"; reducción media $p95$ rep. = "
                + formatear_pct(res["reduccion_p95_pct"])
                + r"; incremento RPS = "
                + formatear_pct(res["incremento_rps_pct"])
                + r"; $\Delta$ errores = "
                + delta_pp
                + r"} \\"
            ),
            (
                r"\multicolumn{7}{p{0.96\textwidth}}{\scriptsize\textit{Nota metodológica:} "
                r"la columna $p95$ reporta el promedio de los percentiles 95 por repetición, no un percentil global agregado; "
                r"la columna \texttt{errores\_pct} corresponde al porcentaje total de errores reportado y no equivale "
                r"exclusivamente a errores HTTP 5xx sin evidencia complementaria de desglose de códigos.} \\"
            ),
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
            "",
        ]
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas), encoding="utf-8")


# ==============================================================================
# Generación de gráficos Matplotlib (300 dpi PNG + PDF vectorial)
# ==============================================================================


def _importar_pyplot():
    """Importa Matplotlib en modo no interactivo (Agg) apto para CMD sin ventana."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9.5,
            "legend.fontsize": 8.5,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "grid.linestyle": "--",
        }
    )
    return plt


def _guardar_y_copiar(fig: Any, nombre_base: str, analysis_dir: Path, figuras_dir: Path) -> list[Path]:
    """Exporta PDF vectorial y PNG a 300 dpi en analysis/ y copia a docs/figuras/."""
    analysis_dir.mkdir(parents=True, exist_ok=True)
    figuras_dir.mkdir(parents=True, exist_ok=True)

    rutas_generadas: list[Path] = []
    for ext, kwargs in ((".pdf", {}), (".png", {"dpi": 300})):
        ruta_analysis = analysis_dir / f"{nombre_base}{ext}"
        fig.savefig(ruta_analysis, bbox_inches="tight", **kwargs)
        rutas_generadas.append(ruta_analysis)

        ruta_figuras = figuras_dir / f"{nombre_base}{ext}"
        if ruta_analysis.resolve() != ruta_figuras.resolve():
            shutil.copy2(ruta_analysis, ruta_figuras)
            rutas_generadas.append(ruta_figuras)
    return rutas_generadas


def generar_grafico_b1(res: dict[str, Any], analysis_dir: Path, figuras_dir: Path) -> list[Path]:
    """Genera fig_b1_multistage (.pdf y .png): tamaño de imagen y tiempos de build/arranque."""
    plt = _importar_pyplot()
    variantes = list(res["variantes"].keys())
    pos = list(range(len(variantes)))

    tamanos = [res["variantes"][v]["tamano_mb"]["media"] for v in variantes]
    tamanos_de = [res["variantes"][v]["tamano_mb"]["de"] for v in variantes]

    sin_cache = [res["variantes"][v]["tiempo_build_sin_cache_s"]["media"] for v in variantes]
    sin_cache_de = [res["variantes"][v]["tiempo_build_sin_cache_s"]["de"] for v in variantes]
    con_cache = [res["variantes"][v]["tiempo_build_con_cache_s"]["media"] for v in variantes]
    con_cache_de = [res["variantes"][v]["tiempo_build_con_cache_s"]["de"] for v in variantes]
    arranque = [res["variantes"][v]["tiempo_arranque_healthy_s"]["media"] for v in variantes]
    arranque_de = [res["variantes"][v]["tiempo_arranque_healthy_s"]["de"] for v in variantes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3))

    # Panel A: Tamaño de imagen (MB)
    colores_tam = ["#4C72B0", "#55A868", "#8172B3", "#CCB974"]
    barras1 = ax1.bar(
        pos,
        tamanos,
        yerr=tamanos_de,
        capsize=4,
        color=[colores_tam[i % len(colores_tam)] for i in pos],
        width=0.52,
        edgecolor="#222222",
        linewidth=0.6,
    )
    ax1.set_title("B1 — Tamaño final de imagen OCI")
    ax1.set_ylabel("Tamaño (MB)")
    ax1.set_xticks(pos)
    ax1.set_xticklabels(variantes)
    ax1.set_ylim(0, max(tamanos) * 1.22)
    for barra, m, d in zip(barras1, tamanos, tamanos_de):
        ax1.text(
            barra.get_x() + barra.get_width() / 2.0,
            m + d + max(tamanos) * 0.025,
            f"{m:.1f} MB",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    if res["reduccion_tamano_pct"] is not None:
        ax1.annotate(
            f"Reducción: {res['reduccion_tamano_pct']:.1f} %",
            xy=(0.5, 0.92),
            xycoords="axes fraction",
            ha="center",
            fontsize=8.5,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "#F0F6EC", "edgecolor": "#55A868"},
        )

    # Panel B: Tiempos (sin caché, con caché y arranque healthy)
    ancho = 0.25
    ax2.bar(
        [p - ancho for p in pos],
        sin_cache,
        yerr=sin_cache_de,
        width=ancho,
        capsize=3,
        label="Build sin caché (s)",
        color="#C44E52",
        edgecolor="#222222",
        linewidth=0.5,
    )
    ax2.bar(
        pos,
        con_cache,
        yerr=con_cache_de,
        width=ancho,
        capsize=3,
        label="Build con caché (s)",
        color="#55A868",
        edgecolor="#222222",
        linewidth=0.5,
    )
    ax2.bar(
        [p + ancho for p in pos],
        arranque,
        yerr=arranque_de,
        width=ancho,
        capsize=3,
        label="Arranque healthy (s)",
        color="#4C72B0",
        edgecolor="#222222",
        linewidth=0.5,
    )
    ax2.set_title("B1 — Tiempos de construcción y arranque")
    ax2.set_ylabel("Tiempo (s)")
    ax2.set_xticks(pos)
    ax2.set_xticklabels(variantes)
    ax2.legend(loc="upper right")

    fig.suptitle("Experimento B1: Comparación de variantes de construcción (media ± DE)", fontsize=11)
    fig.tight_layout()
    rutas = _guardar_y_copiar(fig, "fig_b1_multistage", analysis_dir, figuras_dir)
    plt.close(fig)
    return rutas


def generar_grafico_b2(res: dict[str, Any], analysis_dir: Path, figuras_dir: Path) -> list[Path]:
    """Genera fig_b2_recuperacion (.pdf y .png): tiempos de recuperación por escenario."""
    plt = _importar_pyplot()
    escenarios = list(res["escenarios"].keys())
    validos = [e for e in escenarios if res["escenarios"][e]["n_tiempo_valido"] > 0]

    fig, ax = plt.subplots(figsize=(7.8, 4.3))

    if validos:
        pos = list(range(len(validos)))
        medias = [res["escenarios"][e]["tiempo_recuperacion_ms"]["media"] for e in validos]
        des = [res["escenarios"][e]["tiempo_recuperacion_ms"]["de"] for e in validos]
        barras = ax.bar(
            pos,
            medias,
            yerr=des,
            capsize=4,
            width=0.48,
            color="#4C72B0",
            edgecolor="#222222",
            linewidth=0.6,
            label="Tiempo de recuperación (media ± DE)",
        )
        techo = max(max(m + d for m, d in zip(medias, des)) * 1.25, 16500.0)
        ax.axhline(15000.0, color="#C44E52", linestyle="--", linewidth=1.2, label="Umbral H2 recuperación (15 000 ms)")
        ax.set_ylim(0, techo)
        ax.set_xticks(pos)
        ax.set_xticklabels(validos, rotation=10, ha="right")
        ax.set_ylabel("Tiempo de recuperación (ms)")
        for barra, e, m, d in zip(barras, validos, medias, des):
            n_v = res["escenarios"][e]["n_tiempo_valido"]
            ax.text(
                barra.get_x() + barra.get_width() / 2.0,
                m + d + techo * 0.02,
                f"{m:.0f} ± {d:.0f} ms\n(n={n_v})",
                ha="center",
                va="bottom",
                fontsize=8.2,
            )
        ax.legend(loc="upper right")
    else:
        ax.text(
            0.5,
            0.5,
            "Sin mediciones numéricas aplicables de tiempo_recuperacion_ms en B2",
            ha="center",
            va="center",
            transform=ax.transAxes,
        )
        ax.set_ylabel("Tiempo de recuperación (ms)")

    ax.set_title("Experimento B2: Tiempo de recuperación registrado por escenario")
    fig.tight_layout()
    rutas = _guardar_y_copiar(fig, "fig_b2_recuperacion", analysis_dir, figuras_dir)
    plt.close(fig)
    return rutas


def generar_grafico_b3(res: dict[str, Any], analysis_dir: Path, figuras_dir: Path) -> list[Path]:
    """Genera fig_b3_escalado (.pdf y .png): latencia media/p95 por repetición y RPS."""
    plt = _importar_pyplot()
    niveles = sorted(res["niveles"].keys())
    etiquetas = [f"{r} réplica" if r == 1 else f"{r} réplicas" for r in niveles]
    pos = list(range(len(niveles)))

    lat_media = [res["niveles"][r]["latencia_media_ms"]["media"] for r in niveles]
    lat_media_de = [res["niveles"][r]["latencia_media_ms"]["de"] for r in niveles]
    lat_p95 = [res["niveles"][r]["media_latencia_p95_ms"]["media"] for r in niveles]
    lat_p95_de = [res["niveles"][r]["media_latencia_p95_ms"]["de"] for r in niveles]
    rps_m = [res["niveles"][r]["rps"]["media"] for r in niveles]
    rps_de = [res["niveles"][r]["rps"]["de"] for r in niveles]
    err_m = [res["niveles"][r]["errores_pct"]["media"] for r in niveles]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4))

    # Panel A: Latencias
    ancho = 0.32
    ax1.bar(
        [p - ancho / 2 for p in pos],
        lat_media,
        yerr=lat_media_de,
        width=ancho,
        capsize=4,
        label="Latencia media (ms)",
        color="#4C72B0",
        edgecolor="#222222",
        linewidth=0.6,
    )
    ax1.bar(
        [p + ancho / 2 for p in pos],
        lat_p95,
        yerr=lat_p95_de,
        width=ancho,
        capsize=4,
        label="Media de p95 por repetición (ms)",
        color="#DD8452",
        edgecolor="#222222",
        linewidth=0.6,
    )
    ax1.set_title("B3 — Latencia bajo carga concurrente")
    ax1.set_ylabel("Latencia (ms)")
    ax1.set_xticks(pos)
    ax1.set_xticklabels(etiquetas)
    ax1.legend(loc="upper right")
    if res["reduccion_p95_pct"] is not None:
        ax1.annotate(
            f"Reducción media p95: {res['reduccion_p95_pct']:.1f} %",
            xy=(0.5, 0.78),
            xycoords="axes fraction",
            ha="center",
            fontsize=8.3,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "#FFF4EB", "edgecolor": "#DD8452"},
        )

    # Panel B: Rendimiento (RPS) + anotación de errores_pct
    barras_rps = ax2.bar(
        pos,
        rps_m,
        yerr=rps_de,
        capsize=4,
        width=0.48,
        color="#55A868",
        edgecolor="#222222",
        linewidth=0.6,
        label="Solicitudes por segundo (RPS)",
    )
    ax2.set_title("B3 — Rendimiento (RPS) y tasa de errores")
    ax2.set_ylabel("Solicitudes por segundo (RPS)")
    ax2.set_xticks(pos)
    ax2.set_xticklabels(etiquetas)
    techo_rps = max(m + d for m, d in zip(rps_m, rps_de)) * 1.28
    ax2.set_ylim(0, techo_rps)
    for barra, m, d, e in zip(barras_rps, rps_m, rps_de, err_m):
        ax2.text(
            barra.get_x() + barra.get_width() / 2.0,
            m + d + techo_rps * 0.02,
            f"{m:.1f} RPS\n(err: {e:.2f} %)",
            ha="center",
            va="bottom",
            fontsize=8.3,
        )
    if res["incremento_rps_pct"] is not None:
        ax2.annotate(
            f"Incremento RPS: {res['incremento_rps_pct']:+.1f} %",
            xy=(0.5, 0.90),
            xycoords="axes fraction",
            ha="center",
            fontsize=8.3,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "#F0F6EC", "edgecolor": "#55A868"},
        )

    fig.suptitle("Experimento B3: Escalado horizontal tras Kong (media ± DE)", fontsize=11)
    fig.tight_layout()
    rutas = _guardar_y_copiar(fig, "fig_b3_escalado", analysis_dir, figuras_dir)
    plt.close(fig)
    return rutas


# ==============================================================================
# Interfaz de línea de comandos (CLI) y orquestación atómica
# ==============================================================================


def construir_parser() -> argparse.ArgumentParser:
    """Construye el parser de argumentos CLI con ayuda detallada."""
    parser = argparse.ArgumentParser(
        prog="generar_resultados.py",
        description=(
            "Valida los CSV experimentales de GA-SUM-03 / PE-U2 (B1, B2 y B3) y genera "
            "automáticamente tablas LaTeX (booktabs) y gráficos reproducibles (PNG 300 dpi y PDF vectorial)."
        ),
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=RAIZ_REPO / "data",
        help="Directorio que contiene b1_multistage.csv, b2_fallos.csv y b3_escalado.csv (por defecto: <repo>/data).",
    )
    parser.add_argument(
        "--tablas-dir",
        type=Path,
        default=RAIZ_REPO / "docs" / "tablas",
        help="Directorio de salida para tablas LaTeX (por defecto: <repo>/docs/tablas).",
    )
    parser.add_argument(
        "--analysis-dir",
        type=Path,
        default=RAIZ_REPO / "analysis",
        help="Directorio principal de salida para gráficos (por defecto: <repo>/analysis).",
    )
    parser.add_argument(
        "--figuras-dir",
        type=Path,
        default=RAIZ_REPO / "docs" / "figuras",
        help="Directorio de copias de gráficos para LaTeX (por defecto: <repo>/docs/figuras).",
    )
    parser.add_argument(
        "--experimentos",
        nargs="+",
        choices=["B1", "B2", "B3"],
        default=["B1", "B2", "B3"],
        help="Bloques experimentales a validar/procesar (por defecto: B1 B2 B3).",
    )
    parser.add_argument(
        "--solo-validar",
        action="store_true",
        help="Valida esquemas, tipos y repeticiones sin generar ni sobrescribir tablas ni gráficos.",
    )
    return parser


def _fmt_float(valor: float | None, sufijo: str = "", *, con_signo: bool = False) -> str:
    """Formatea un float para consola sin fallar si el valor es None."""
    if valor is None or not math.isfinite(valor):
        return "N/A"
    return (f"{valor:+.2f}" if con_signo else f"{valor:.2f}") + sufijo


def imprimir_resumen(resultados: dict[str, dict[str, Any]]) -> None:
    """Muestra por consola un resumen claro de los estadísticos y advertencias."""
    for clave, res in resultados.items():
        print(f"\n--- Resumen {clave} ({res['archivo']}) ---")
        if clave == "B1":
            for var, d in res["variantes"].items():
                print(
                    f"  Variante {var} (n={d['n']}): "
                    f"tamaño={_fmt_float(d['tamano_mb']['media'])}±{_fmt_float(d['tamano_mb']['de'])} MB | "
                    f"sin_cache={_fmt_float(d['tiempo_build_sin_cache_s']['media'])}±{_fmt_float(d['tiempo_build_sin_cache_s']['de'])} s | "
                    f"con_cache={_fmt_float(d['tiempo_build_con_cache_s']['media'])}±{_fmt_float(d['tiempo_build_con_cache_s']['de'])} s "
                    f"(ahorro={_fmt_float(d['reduccion_cache_pct'], ' %')}) | "
                    f"healthy={_fmt_float(d['tiempo_arranque_healthy_s']['media'])}±{_fmt_float(d['tiempo_arranque_healthy_s']['de'])} s"
                )
            if res["reduccion_tamano_pct"] is not None:
                print(
                    f"  Reducción de tamaño ({res['comparacion_etiqueta']}): "
                    f"{_fmt_float(res['reduccion_tamano_pct'], ' %')}"
                )
        elif clave == "B2":
            for esc, d in res["escenarios"].items():
                rec = (
                    f"{_fmt_float(d['tiempo_recuperacion_ms']['media'])}±{_fmt_float(d['tiempo_recuperacion_ms']['de'])} ms"
                    if d["n_tiempo_valido"] > 0
                    else "No aplica"
                )
                print(
                    f"  Escenario {esc} (n={d['n_total']}): HTTP={d['frecuencias_http']} | "
                    f"cod={d['frecuencias_codigo_error']} | health={d['frecuencias_healthcheck']} | rec={rec}"
                )
        elif clave == "B3":
            for rep, d in res["niveles"].items():
                print(
                    f"  {rep} réplica(s) (n={d['n']}): "
                    f"lat_media={_fmt_float(d['latencia_media_ms']['media'])}±{_fmt_float(d['latencia_media_ms']['de'])} ms | "
                    f"media_p95_rep={_fmt_float(d['media_latencia_p95_ms']['media'])}±{_fmt_float(d['media_latencia_p95_ms']['de'])} ms | "
                    f"RPS={_fmt_float(d['rps']['media'])}±{_fmt_float(d['rps']['de'])} | "
                    f"errores={_fmt_float(d['errores_pct']['media'])}±{_fmt_float(d['errores_pct']['de'])} %"
                )
            print(
                f"  Variación 1 -> 3 réplicas: red_lat_media={_fmt_float(res['reduccion_latencia_media_pct'], ' %')} | "
                f"red_p95={_fmt_float(res['reduccion_p95_pct'], ' %')} | "
                f"inc_RPS={_fmt_float(res['incremento_rps_pct'], ' %', con_signo=True)} | "
                f"delta_errores={_fmt_float(res['delta_errores_pp'], ' pp', con_signo=True)}"
            )
        for adv in res.get("advertencias", []):
            print(f"  [AVISO] {adv}")


def ejecutar(argv: list[str] | None = None) -> int:
    """Punto de entrada principal con validación atómica previa a cualquier escritura."""
    parser = construir_parser()
    args = parser.parse_args(argv)

    especificaciones = {
        "B1": (args.data_dir / "b1_multistage.csv", procesar_b1),
        "B2": (args.data_dir / "b2_fallos.csv", procesar_b2),
        "B3": (args.data_dir / "b3_escalado.csv", procesar_b3),
    }

    resultados: dict[str, dict[str, Any]] = {}
    archivos_ausentes: list[str] = []
    errores_validacion: list[str] = []

    # Fase 1: Validar TODOS los bloques solicitados antes de generar un solo archivo.
    for bloque in args.experimentos:
        ruta_csv, funcion_proc = especificaciones[bloque]
        try:
            resultados[bloque] = funcion_proc(ruta_csv)
            print(f"[OK] {bloque}: validación superada ({ruta_csv}).")
        except ErrorArchivoAusente as exc:
            archivos_ausentes.append(f"{bloque}: {exc}")
            print(f"[FALTANTE] {bloque}: {exc}", file=sys.stderr)
        except ErrorValidacionCSV as exc:
            errores_validacion.append(f"{bloque}: {exc}")
            print(f"[ERROR] {bloque}: validación fallida en {exc.archivo}:", file=sys.stderr)
            for err in exc.errores:
                print(f"  - {err}", file=sys.stderr)

    if archivos_ausentes or errores_validacion:
        print(
            "\n[DETENIDO] No se generaron tablas ni gráficos porque existen CSV ausentes o con errores de validación.",
            file=sys.stderr,
        )
        return 2 if (archivos_ausentes and not errores_validacion) else 1

    imprimir_resumen(resultados)

    if args.solo_validar:
        print("\n[OK] Modo --solo-validar completado sin escribir archivos de salida.")
        return 0

    # Fase 2: Generar tablas LaTeX y gráficos únicamente tras validar todo en limpio.
    salidas: list[Path] = []
    if "B1" in resultados:
        t1 = args.tablas_dir / "tabla_b1.tex"
        generar_tabla_b1_tex(resultados["B1"], t1)
        salidas.append(t1)
        salidas.extend(generar_grafico_b1(resultados["B1"], args.analysis_dir, args.figuras_dir))

    if "B2" in resultados:
        t2 = args.tablas_dir / "tabla_b2.tex"
        generar_tabla_b2_tex(resultados["B2"], t2)
        salidas.append(t2)
        salidas.extend(generar_grafico_b2(resultados["B2"], args.analysis_dir, args.figuras_dir))

    if "B3" in resultados:
        t3 = args.tablas_dir / "tabla_b3.tex"
        generar_tabla_b3_tex(resultados["B3"], t3)
        salidas.append(t3)
        salidas.extend(generar_grafico_b3(resultados["B3"], args.analysis_dir, args.figuras_dir))

    print(f"\n[OK] Generación completada ({len(salidas)} archivos escritos):")
    for ruta_salida in salidas:
        print(f"  - {ruta_salida}")
    return 0


if __name__ == "__main__":
    sys.exit(ejecutar())
