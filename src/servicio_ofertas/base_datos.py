"""Acceso a bd_ofertas (PostgreSQL). Todas las consultas usan parámetros."""
from pathlib import Path

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from .config import Configuracion

ESQUEMA = Path(__file__).with_name("esquema.sql")
# Identificador del candado que evita crear el esquema desde dos réplicas a la vez.
CANDADO_ESQUEMA = 330001
COLUMNAS_EDITABLES = ("titulo", "descripcion", "carrera", "requisitos", "ubicacion", "modalidad")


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
            "options": "-c statement_timeout=2000",
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=10,
        timeout=2,
        check=ConnectionPool.check_connection,
        open=False,
    )


def preparar(pool: ConnectionPool) -> None:
    with pool.connection() as con:
        con.execute("SELECT pg_advisory_xact_lock(%s)", (CANDADO_ESQUEMA,))
        con.execute(ESQUEMA.read_text(encoding="utf-8"))


def comprobar(pool: ConnectionPool) -> None:
    with pool.connection() as con:
        con.execute("SELECT 1")


def _patron(valor: str) -> str:
    """Escapa los comodines de LIKE para que el texto del usuario se busque literal."""
    return "%" + valor.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def condiciones_listado(visibilidad: dict, filtros: dict) -> tuple[str, list]:
    """Arma el WHERE del listado: primero la visibilidad del rol y luego los filtros."""
    partes, parametros = [], []
    if visibilidad["rol"] != "ADMIN":
        publica = "(estado = 'APROBADA' AND fecha_cierre >= %s)"
        parametros.append(visibilidad["hoy"])
        if visibilidad["rol"] == "EMPRESA":
            publica = f"({publica} OR empresa_id = %s)"
            parametros.append(visibilidad["usuario_id"])
        partes.append(publica)
    if filtros.get("texto"):
        partes.append("(titulo ILIKE %s OR descripcion ILIKE %s)")
        parametros += [_patron(filtros["texto"])] * 2
    for campo in ("carrera", "ubicacion"):
        if filtros.get(campo):
            partes.append(f"{campo} ILIKE %s")
            parametros.append(_patron(filtros[campo]))
    for campo in ("modalidad", "origen", "estado"):
        if filtros.get(campo):
            partes.append(f"{campo} = %s")
            parametros.append(filtros[campo])
    return (" WHERE " + " AND ".join(partes)) if partes else "", parametros


def listar(con, visibilidad: dict, filtros: dict, limite: int, desplazamiento: int):
    where, parametros = condiciones_listado(visibilidad, filtros)
    total = con.execute(f"SELECT count(*) AS total FROM ofertas{where}", parametros).fetchone()["total"]
    filas = con.execute(
        f"SELECT * FROM ofertas{where} ORDER BY creada_en DESC, id LIMIT %s OFFSET %s",
        [*parametros, limite, desplazamiento],
    ).fetchall()
    return filas, total


def obtener(con, oferta_id, bloquear: bool = False):
    # FOR UPDATE serializa dos cambios simultáneos sobre la misma oferta.
    sufijo = " FOR UPDATE" if bloquear else ""
    return con.execute(f"SELECT * FROM ofertas WHERE id = %s{sufijo}", (oferta_id,)).fetchone()


def insertar(con, empresa_id, datos: dict):
    return con.execute(
        "INSERT INTO ofertas (empresa_id, titulo, descripcion, carrera, requisitos, ubicacion, "
        "modalidad, origen, fecha_cierre) VALUES (%s, %s, %s, %s, %s, %s, %s, 'INTERNA', %s) "
        "RETURNING *",
        (empresa_id, *(datos[c] for c in COLUMNAS_EDITABLES), datos["fechaCierre"]),
    ).fetchone()


def actualizar(con, oferta_id, datos: dict):
    """Reemplaza los datos editables y devuelve la oferta a PENDIENTE_VALIDACION."""
    asignaciones = ", ".join(f"{c} = %s" for c in COLUMNAS_EDITABLES)
    return con.execute(
        f"UPDATE ofertas SET {asignaciones}, fecha_cierre = %s, "
        "estado = 'PENDIENTE_VALIDACION', actualizada_en = now() WHERE id = %s RETURNING *",
        (*(datos[c] for c in COLUMNAS_EDITABLES), datos["fechaCierre"], oferta_id),
    ).fetchone()


def cambiar_estado(con, oferta_id, estado: str):
    return con.execute(
        "UPDATE ofertas SET estado = %s, actualizada_en = now() WHERE id = %s RETURNING *",
        (estado, oferta_id),
    ).fetchone()


def insertar_revision(con, oferta_id, decision: str, motivo, revisada_por):
    return con.execute(
        "INSERT INTO revisiones (oferta_id, decision, motivo, revisada_por) "
        "VALUES (%s, %s, %s, %s) RETURNING *",
        (oferta_id, decision, motivo, revisada_por),
    ).fetchone()


def guardar_evento(con, evento: dict) -> None:
    con.execute(
        "INSERT INTO outbox_eventos (id, tipo, cuerpo) VALUES (%s, %s, %s)",
        (evento["eventId"], evento["eventType"], Jsonb(evento)),
    )


def eventos_pendientes(con, limite: int):
    # SKIP LOCKED permite varias réplicas del publicador sin enviar dos veces el mismo lote.
    return con.execute(
        "SELECT id, tipo, cuerpo FROM outbox_eventos WHERE publicado_en IS NULL "
        "ORDER BY creado_en LIMIT %s FOR UPDATE SKIP LOCKED",
        (limite,),
    ).fetchall()


def marcar_publicado(con, evento_id) -> None:
    con.execute("UPDATE outbox_eventos SET publicado_en = now() WHERE id = %s", (evento_id,))


def sumar_intento(con, evento_id) -> None:
    con.execute("UPDATE outbox_eventos SET intentos = intentos + 1 WHERE id = %s", (evento_id,))
