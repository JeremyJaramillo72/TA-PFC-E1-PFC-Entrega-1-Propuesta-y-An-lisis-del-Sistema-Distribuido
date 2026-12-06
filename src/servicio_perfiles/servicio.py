"""Casos de uso de perfiles: expediente, hoja de vida, favoritos y elegibilidad."""
import math
import uuid

from psycopg_pool import ConnectionPool

from . import base_datos
from .errores import AccesoDenegado, NoEncontrado, SolicitudInvalida
from .esquemas import a_favorito, a_perfil
from .seguridad import Usuario, exigir_rol

TAMANO_MAXIMO_CV = 5 * 1024 * 1024
FIRMA_PDF = b"%PDF-"


def validar_pdf(contenido: bytes) -> None:
    if not contenido.startswith(FIRMA_PDF):
        raise SolicitudInvalida([{"campo": "cuerpo", "mensaje": "El archivo debe ser un PDF."}])


class ServicioPerfiles:
    def __init__(self, pool: ConnectionPool):
        self.pool = pool

    # ------------------------------------------------------------- Perfil propio
    def obtener_propio(self, usuario: Usuario) -> dict:
        exigir_rol(usuario, "GRADUADO")
        with self.pool.connection() as con:
            fila = base_datos.obtener_perfil(con, usuario.id)
        if fila is None:
            raise NoEncontrado()
        return a_perfil(fila)

    def guardar_propio(self, usuario: Usuario, habilidades: list, disponible: bool) -> dict:
        exigir_rol(usuario, "GRADUADO")
        # Se quitan repetidos sin importar mayúsculas y se conserva el orden de llegada.
        vistas, unicas = set(), []
        for habilidad in habilidades:
            if habilidad.casefold() not in vistas:
                vistas.add(habilidad.casefold())
                unicas.append(habilidad)
        with self.pool.connection() as con:
            self._asegurar_perfil(con, usuario)
            base_datos.actualizar_perfil(con, usuario.id, unicas, disponible)
            return a_perfil(base_datos.obtener_perfil(con, usuario.id))

    def guardar_cv(self, usuario: Usuario, contenido: bytes) -> None:
        exigir_rol(usuario, "GRADUADO")
        validar_pdf(contenido)
        with self.pool.connection() as con:
            self._asegurar_perfil(con, usuario)
            base_datos.guardar_cv(con, usuario.id, contenido)

    def _asegurar_perfil(self, con, usuario: Usuario) -> None:
        """Crea el perfil la primera vez, solo si el correo del token está en el padrón."""
        if base_datos.obtener_perfil(con, usuario.id) is not None:
            return
        registro = usuario.correo and base_datos.buscar_en_padron(con, usuario.correo)
        if not registro or not registro["habilitado"]:
            raise AccesoDenegado([{
                "campo": "correo",
                "mensaje": "El correo de la cuenta no consta en el padrón de graduados de la UTEQ.",
            }])
        base_datos.crear_perfil(con, usuario.id, registro["correo"])

    # ---------------------------------------------------------------- Favoritos
    def listar_favoritos(self, usuario: Usuario, page: int, size: int) -> dict:
        exigir_rol(usuario, "GRADUADO")
        with self.pool.connection() as con:
            filas, total = base_datos.listar_favoritos(con, usuario.id, size, (page - 1) * size)
        return {
            "contenido": [a_favorito(f) for f in filas],
            "pagina": {
                "page": page,
                "size": size,
                "totalElementos": total,
                "totalPaginas": math.ceil(total / size),
            },
        }

    def agregar_favorito(self, usuario: Usuario, oferta_id: uuid.UUID) -> None:
        exigir_rol(usuario, "GRADUADO")
        with self.pool.connection() as con:
            base_datos.agregar_favorito(con, usuario.id, oferta_id)

    def quitar_favorito(self, usuario: Usuario, oferta_id: uuid.UUID) -> None:
        exigir_rol(usuario, "GRADUADO")
        with self.pool.connection() as con:
            eliminado = base_datos.quitar_favorito(con, usuario.id, oferta_id)
        if not eliminado:
            raise NoEncontrado()

    # ------------------------------------------------------ Consulta de terceros
    def _autorizar_tercero(self, con, usuario: Usuario, graduado_id: uuid.UUID) -> None:
        if usuario.rol == "ADMIN":
            return
        if usuario.rol == "GRADUADO" and usuario.id == graduado_id:
            return
        if usuario.rol == "EMPRESA" and base_datos.tiene_acceso(con, usuario.id, graduado_id):
            return
        raise AccesoDenegado()

    def obtener_de_graduado(self, usuario: Usuario, graduado_id: uuid.UUID) -> dict:
        exigir_rol(usuario, "EMPRESA", "ADMIN")
        with self.pool.connection() as con:
            self._autorizar_tercero(con, usuario, graduado_id)
            fila = base_datos.obtener_perfil(con, graduado_id)
        if fila is None:
            raise NoEncontrado()
        return a_perfil(fila)

    def descargar_cv(self, usuario: Usuario, graduado_id: uuid.UUID) -> bytes:
        with self.pool.connection() as con:
            self._autorizar_tercero(con, usuario, graduado_id)
            contenido = base_datos.leer_cv(con, graduado_id)
        if contenido is None:
            raise NoEncontrado()
        return contenido

    # ----------------------------------------------------------- gRPC interno
    def verificar_elegibilidad(self, graduado_id: uuid.UUID) -> dict:
        """Regla de RF-05: perfil creado, habilitado en el padrón y disponible."""
        with self.pool.connection() as con:
            fila = base_datos.obtener_perfil(con, graduado_id)
        if fila is None:
            return {"elegible": False, "perfil": None,
                    "motivo": "El graduado no tiene perfil registrado en servicio-perfiles."}
        if not fila["habilitado"]:
            motivo = "El graduado no está habilitado en el padrón institucional."
        elif not fila["disponible"]:
            motivo = "El graduado indicó que no está disponible para nuevas ofertas."
        else:
            motivo = ""
        return {"elegible": not motivo, "perfil": fila, "motivo": motivo or "Graduado habilitado."}

    # ------------------------------------------------------- Eventos consumidos
    def registrar_postulacion(self, evento: dict) -> bool:
        """postulacion.registrada: la empresa de la oferta gana acceso al perfil y al CV.

        Devuelve False si el evento ya se había aplicado (RabbitMQ entrega al menos una vez).
        """
        payload = evento["payload"]
        empresa_id = uuid.UUID(payload["empresaId"])
        graduado_id = uuid.UUID(payload["graduadoId"])
        with self.pool.connection() as con:
            if not base_datos.registrar_evento(con, uuid.UUID(evento["eventId"]), evento["eventType"]):
                return False
            base_datos.otorgar_acceso(con, empresa_id, graduado_id)
        return True
