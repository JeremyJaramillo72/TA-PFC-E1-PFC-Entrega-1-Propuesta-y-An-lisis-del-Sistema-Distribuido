"""Acceso a bd_postulaciones (PostgreSQL). Todas las consultas usan parámetros."""
from pathlib import Path

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from .config import Configuracion

ESQUEMA = Path(__file__).with_name("esquema.sql")
# Identificador del candado que evita crear el esquema desde dos réplicas a la vez.
CANDADO_ESQUEMA = 350001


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


def bloquear_graduado(con, graduado_id) -> None:
    """Serializa, hasta el fin de la transacción, las postulaciones simultáneas de un graduado."""
    con.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(graduado_id),))


def buscar_clave(con, graduado_id, clave):
    return con.execute(
        "SELECT huella, postulacion_id FROM claves_idempotencia WHERE graduado_id = %s AND clave = %s",
        (graduado_id, clave),
    ).fetchone()


def guardar_clave(con, graduado_id, clave, huella: str, postulacion_id) -> None:
    con.execute(
        "INSERT INTO claves_idempotencia (graduado_id, clave, huella, postulacion_id) "
        "VALUES (%s, %s, %s, %s)",
        (graduado_id, clave, huella, postulacion_id),
    )


def buscar_por_oferta(con, graduado_id, oferta_id):
    return con.execute(
        "SELECT * FROM postulaciones WHERE graduado_id = %s AND oferta_id = %s",
        (graduado_id, oferta_id),
    ).fetchone()


def insertar(con, graduado_id, oferta_id, empresa_id, carrera: str):
    return con.execute(
        "INSERT INTO postulaciones (graduado_id, oferta_id, empresa_id, carrera) "
        "VALUES (%s, %s, %s, %s) RETURNING *",
        (graduado_id, oferta_id, empresa_id, carrera),
    ).fetchone()


def obtener(con, postulacion_id, bloquear: bool = False):
    sufijo = " FOR UPDATE" if bloquear else ""
    return con.execute(
        f"SELECT * FROM postulaciones WHERE id = %s{sufijo}", (postulacion_id,)
    ).fetchone()


def cambiar_estado(con, postulacion_id, estado: str):
    return con.execute(
        "UPDATE postulaciones SET estado = %s, actualizada_en = now() WHERE id = %s RETURNING *",
        (estado, postulacion_id),
    ).fetchone()


def agregar_historial(con, postulacion_id, estado: str, actor_id, origen: str):
    return con.execute(
        "INSERT INTO historial_estados (postulacion_id, estado, actor_id, origen) "
        "VALUES (%s, %s, %s, %s) RETURNING cambiado_en",
        (postulacion_id, estado, actor_id, origen),
    ).fetchone()


def historiales(con, ids: list) -> dict:
    """Historial de varias postulaciones en una sola consulta, ordenado por llegada."""
    resultado = {i: [] for i in ids}
    if ids:
        for fila in con.execute(
            "SELECT postulacion_id, estado, cambiado_en FROM historial_estados "
            "WHERE postulacion_id = ANY(%s) ORDER BY id",
            (ids,),
        ):
            resultado[fila["postulacion_id"]].append(fila)
    return resultado


def condiciones_listado(usuario_id, rol: str, filtros: dict) -> tuple[str, list]:
    """Arma el WHERE del listado: primero la visibilidad del rol y luego los filtros."""
    partes, parametros = [], []
    if rol == "GRADUADO":
        partes.append("graduado_id = %s")
        parametros.append(usuario_id)
    elif rol == "EMPRESA":
        partes.append("empresa_id = %s")
        parametros.append(usuario_id)
    for campo, columna in (("ofertaId", "oferta_id"), ("estado", "estado")):
        if filtros.get(campo):
            partes.append(f"{columna} = %s")
            parametros.append(filtros[campo])
    return (" WHERE " + " AND ".join(partes)) if partes else "", parametros


def listar(con, usuario_id, rol: str, filtros: dict, limite: int, desplazamiento: int):
    where, parametros = condiciones_listado(usuario_id, rol, filtros)
    total = con.execute(
        f"SELECT count(*) AS total FROM postulaciones{where}", parametros
    ).fetchone()["total"]
    filas = con.execute(
        f"SELECT * FROM postulaciones{where} ORDER BY creada_en DESC, id LIMIT %s OFFSET %s",
        [*parametros, limite, desplazamiento],
    ).fetchall()
    return filas, total


def abiertas_de_oferta(con, oferta_id):
    """Postulaciones que la saga debe cerrar, bloqueadas para no cruzarse con la empresa."""
    return con.execute(
        "SELECT * FROM postulaciones WHERE oferta_id = %s AND estado IN ('ENVIADA', 'EN_REVISION') "
        "ORDER BY creada_en FOR UPDATE",
        (oferta_id,),
    ).fetchall()


def registrar_evento(con, event_id, tipo: str) -> bool:
    """Devuelve False si el evento ya se había procesado (entrega duplicada)."""
    cursor = con.execute(
        "INSERT INTO eventos_procesados (event_id, tipo) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (event_id, tipo),
    )
    return cursor.rowcount == 1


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
