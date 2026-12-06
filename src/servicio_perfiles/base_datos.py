"""Acceso a bd_perfiles (PostgreSQL). Todas las consultas usan parámetros."""
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import Configuracion

ESQUEMA = Path(__file__).with_name("esquema.sql")
# Identificador del candado que evita crear el esquema desde dos réplicas a la vez.
CANDADO_ESQUEMA = 340001
# Columnas del perfil junto con los datos del padrón; nunca incluye el PDF.
COLUMNAS_PERFIL = (
    "p.graduado_id, p.correo, p.habilidades, p.disponible, p.cv IS NOT NULL AS tiene_cv, "
    "p.actualizado_en, d.codigo, d.nombre_completo, d.carrera, d.habilitado"
)
# Padrón de demostración con datos ficticios; solo se carga con APP_ENV=development.
PADRON_DEMO = (
    ("GRAD-DEMO-001", "Graduado Demo", "Ingeniería en Software"),
    ("GRAD-TEST-004", "Graduada Prueba Agroindustrial", "Ingeniería Agroindustrial"),
)
CORREO_SEGUNDO_DEMO = "graduada.prueba@uteq.edu.ec"


def crear_pool(config: Configuracion) -> ConnectionPool:
    """Crea el pool sin abrirlo; se abre al arrancar la aplicación."""
    return ConnectionPool(
        kwargs={
            "host": config.db_host,
            "port": config.db_port,
            "dbname": config.db_nombre,
            "user": config.db_usuario,
            "password": config.db_contrasena,
            "connect_timeout": 2,
            "options": "-c statement_timeout=5000",
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=10,
        timeout=2,
        check=ConnectionPool.check_connection,
        open=False,
    )


def preparar(pool: ConnectionPool, config: Configuracion) -> None:
    with pool.connection() as con:
        con.execute("SELECT pg_advisory_xact_lock(%s)", (CANDADO_ESQUEMA,))
        con.execute(ESQUEMA.read_text(encoding="utf-8"))
        if config.es_desarrollo:
            correos = (config.correo_graduado_demo, CORREO_SEGUNDO_DEMO)
            for correo, (codigo, nombre, carrera) in zip(correos, PADRON_DEMO):
                if correo:
                    agregar_al_padron(con, correo, codigo, nombre, carrera)


def comprobar(pool: ConnectionPool) -> None:
    with pool.connection() as con:
        con.execute("SELECT 1")


def agregar_al_padron(con, correo, codigo, nombre, carrera, habilitado=True) -> None:
    con.execute(
        "INSERT INTO padron (correo, codigo, nombre_completo, carrera, habilitado) "
        "VALUES (%s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
        (correo.lower(), codigo, nombre, carrera, habilitado),
    )


def buscar_en_padron(con, correo: str):
    return con.execute("SELECT * FROM padron WHERE correo = %s", (correo,)).fetchone()


def obtener_perfil(con, graduado_id):
    return con.execute(
        f"SELECT {COLUMNAS_PERFIL} FROM perfiles p JOIN padron d ON d.correo = p.correo "
        "WHERE p.graduado_id = %s",
        (graduado_id,),
    ).fetchone()


def crear_perfil(con, graduado_id, correo: str) -> None:
    con.execute(
        "INSERT INTO perfiles (graduado_id, correo) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (graduado_id, correo),
    )


def actualizar_perfil(con, graduado_id, habilidades: list, disponible: bool) -> None:
    con.execute(
        "UPDATE perfiles SET habilidades = %s, disponible = %s, actualizado_en = now() "
        "WHERE graduado_id = %s",
        (habilidades, disponible, graduado_id),
    )


def guardar_cv(con, graduado_id, contenido: bytes) -> None:
    con.execute(
        "UPDATE perfiles SET cv = %s, cv_subido_en = now(), actualizado_en = now() "
        "WHERE graduado_id = %s",
        (contenido, graduado_id),
    )


def leer_cv(con, graduado_id):
    fila = con.execute("SELECT cv FROM perfiles WHERE graduado_id = %s", (graduado_id,)).fetchone()
    return None if fila is None or fila["cv"] is None else bytes(fila["cv"])


def listar_favoritos(con, graduado_id, limite: int, desplazamiento: int):
    total = con.execute(
        "SELECT count(*) AS total FROM favoritos WHERE graduado_id = %s", (graduado_id,)
    ).fetchone()["total"]
    filas = con.execute(
        "SELECT oferta_id, agregado_en FROM favoritos WHERE graduado_id = %s "
        "ORDER BY agregado_en DESC, oferta_id LIMIT %s OFFSET %s",
        (graduado_id, limite, desplazamiento),
    ).fetchall()
    return filas, total


def agregar_favorito(con, graduado_id, oferta_id) -> None:
    con.execute(
        "INSERT INTO favoritos (graduado_id, oferta_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (graduado_id, oferta_id),
    )


def quitar_favorito(con, graduado_id, oferta_id) -> bool:
    cursor = con.execute(
        "DELETE FROM favoritos WHERE graduado_id = %s AND oferta_id = %s", (graduado_id, oferta_id)
    )
    return cursor.rowcount > 0


def tiene_acceso(con, empresa_id, graduado_id) -> bool:
    return con.execute(
        "SELECT 1 FROM accesos_empresa WHERE empresa_id = %s AND graduado_id = %s",
        (empresa_id, graduado_id),
    ).fetchone() is not None


def registrar_evento(con, event_id, tipo: str) -> bool:
    """Devuelve False si el evento ya se había procesado (entrega duplicada)."""
    cursor = con.execute(
        "INSERT INTO eventos_procesados (event_id, tipo) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (event_id, tipo),
    )
    return cursor.rowcount == 1


def otorgar_acceso(con, empresa_id, graduado_id) -> None:
    con.execute(
        "INSERT INTO accesos_empresa (empresa_id, graduado_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (empresa_id, graduado_id),
    )
