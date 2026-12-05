"""Casos de uso de ofertas: buscar, publicar, editar, cerrar, revisar y verificar vacante."""
import math
from datetime import date, datetime, timedelta, timezone

from psycopg_pool import ConnectionPool

from . import base_datos, eventos
from .errores import AccesoDenegado, Conflicto, NoEncontrado, SolicitudInvalida
from .esquemas import a_oferta, a_revision
from .seguridad import Usuario, exigir_rol

# Ecuador continental no usa horario de verano: UTC-5 todo el año.
ZONA_ECUADOR = timezone(timedelta(hours=-5), "America/Guayaquil")
MOTIVO_CIERRE = {"EMPRESA": "CIERRE_MANUAL", "ADMIN": "BAJA_ADMINISTRATIVA"}


def hoy() -> date:
    return datetime.now(ZONA_ECUADOR).date()


def es_visible(usuario: Usuario, oferta: dict, dia: date) -> bool:
    """Misma regla que base_datos.condiciones_listado, para consultas de una sola oferta."""
    if usuario.rol == "ADMIN":
        return True
    publica = oferta["estado"] == "APROBADA" and oferta["fecha_cierre"] >= dia
    return publica or (usuario.rol == "EMPRESA" and oferta["empresa_id"] == usuario.id)


def validar_fecha_cierre(fecha: date) -> None:
    if fecha <= hoy():
        raise SolicitudInvalida([{"campo": "fechaCierre", "mensaje": "Debe ser posterior a la fecha actual."}])


class ServicioOfertas:
    def __init__(self, pool: ConnectionPool, aviso_eventos=lambda: None):
        self.pool = pool
        # Se llama después de confirmar una transacción que guardó eventos en la outbox.
        self.aviso_eventos = aviso_eventos

    def listar(self, usuario: Usuario, filtros: dict, page: int, size: int) -> dict:
        visibilidad = {"rol": usuario.rol, "usuario_id": usuario.id, "hoy": hoy()}
        with self.pool.connection() as con:
            filas, total = base_datos.listar(con, visibilidad, filtros, size, (page - 1) * size)
        return {
            "contenido": [a_oferta(f) for f in filas],
            "pagina": {
                "page": page,
                "size": size,
                "totalElementos": total,
                "totalPaginas": math.ceil(total / size),
            },
        }

    def obtener(self, usuario: Usuario, oferta_id) -> dict:
        with self.pool.connection() as con:
            oferta = base_datos.obtener(con, oferta_id)
        # Una oferta que el rol no puede ver responde igual que una inexistente.
        if oferta is None or not es_visible(usuario, oferta, hoy()):
            raise NoEncontrado()
        return a_oferta(oferta)

    def crear(self, usuario: Usuario, datos: dict) -> dict:
        exigir_rol(usuario, "EMPRESA")
        validar_fecha_cierre(datos["fechaCierre"])
        with self.pool.connection() as con:
            # El empresaId sale del token, nunca del cuerpo.
            return a_oferta(base_datos.insertar(con, usuario.id, datos))

    def actualizar(self, usuario: Usuario, oferta_id, datos: dict) -> dict:
        exigir_rol(usuario, "EMPRESA")
        validar_fecha_cierre(datos["fechaCierre"])
        with self.pool.connection() as con:
            oferta = self._propia(con, usuario, oferta_id)
            if oferta["estado"] == "CERRADA":
                raise Conflicto()
            return a_oferta(base_datos.actualizar(con, oferta_id, datos))

    def cerrar(self, usuario: Usuario, oferta_id, correlation_id: str) -> None:
        exigir_rol(usuario, "EMPRESA", "ADMIN")
        with self.pool.connection() as con:
            oferta = self._propia(con, usuario, oferta_id)
            if oferta["estado"] == "CERRADA":
                return  # Idempotente: repetir el cierre no publica otro evento.
            cerrada = base_datos.cambiar_estado(con, oferta_id, "CERRADA")
            base_datos.guardar_evento(con, eventos.oferta_cerrada(
                cerrada, usuario.id, usuario.rol, MOTIVO_CIERRE[usuario.rol], correlation_id
            ))
        self.aviso_eventos()

    def revisar(self, usuario: Usuario, oferta_id, decision: str, motivo, correlation_id: str) -> dict:
        exigir_rol(usuario, "ADMIN")
        with self.pool.connection() as con:
            oferta = base_datos.obtener(con, oferta_id, bloquear=True)
            if oferta is None:
                raise NoEncontrado()
            if oferta["estado"] != "PENDIENTE_VALIDACION":
                raise Conflicto()
            revision = base_datos.insertar_revision(con, oferta_id, decision, motivo, usuario.id)
            oferta = base_datos.cambiar_estado(con, oferta_id, decision)
            if decision == "APROBADA":
                base_datos.guardar_evento(con, eventos.oferta_aprobada(oferta, revision, correlation_id))
        if decision == "APROBADA":
            self.aviso_eventos()
        return a_revision(revision)

    def verificar_vacante(self, oferta_id) -> dict:
        """Consulta interna de servicio-postulaciones por gRPC (RF-05)."""
        with self.pool.connection() as con:
            oferta = base_datos.obtener(con, oferta_id)
        if oferta is None:
            return {"disponible": False, "oferta": None, "motivo": "La oferta no existe."}
        if oferta["origen"] != "INTERNA":
            motivo = "Las ofertas externas se postulan en su portal de origen."
        elif oferta["estado"] != "APROBADA":
            motivo = f"La oferta está en estado {oferta['estado']}."
        elif oferta["fecha_cierre"] < hoy():
            motivo = "La fecha de cierre de la oferta ya pasó."
        else:
            return {"disponible": True, "oferta": oferta, "motivo": "La vacante admite postulaciones."}
        return {"disponible": False, "oferta": oferta, "motivo": motivo}

    @staticmethod
    def _propia(con, usuario: Usuario, oferta_id) -> dict:
        """Bloquea la oferta y comprueba que la EMPRESA sea su dueña (el ADMIN puede todas)."""
        oferta = base_datos.obtener(con, oferta_id, bloquear=True)
        if oferta is None or not es_visible(usuario, oferta, hoy()):
            raise NoEncontrado()
        if usuario.rol == "EMPRESA" and oferta["empresa_id"] != usuario.id:
            raise AccesoDenegado()
        return oferta
