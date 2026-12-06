"""Casos de uso de postulaciones: postular, consultar, cambiar estado y saga de oferta cerrada."""
import hashlib
import json
import logging
import math
import uuid

from psycopg_pool import ConnectionPool

from . import base_datos, eventos
from .clientes_grpc import DependenciaCaida
from .errores import AccesoDenegado, Conflicto, DependenciaNoDisponible, NoEncontrado
from .esquemas import TRANSICIONES, a_postulacion
from .seguridad import Usuario, exigir_rol

logger = logging.getLogger("servicio_postulaciones")


def huella(oferta_id: uuid.UUID) -> str:
    """SHA-256 del cuerpo normalizado: el mismo JSON con otro formato da la misma huella."""
    cuerpo = json.dumps({"ofertaId": str(oferta_id)}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(cuerpo.encode("utf-8")).hexdigest()


def detalle(campo: str, mensaje: str) -> list:
    return [{"campo": campo, "mensaje": mensaje}]


class ServicioPostulaciones:
    def __init__(self, pool: ConnectionPool, clientes, aviso_eventos=lambda: None):
        self.pool = pool
        self.clientes = clientes
        # Se llama después de confirmar una transacción que guardó eventos en la outbox.
        self.aviso_eventos = aviso_eventos

    # ---------------------------------------------------------------- Postular
    def postular(self, usuario: Usuario, oferta_id: uuid.UUID, clave: uuid.UUID,
                 correlation_id: str) -> tuple[dict, bool]:
        """Devuelve (postulación, creada). creada=False es un reintento idempotente (200)."""
        exigir_rol(usuario, "GRADUADO")
        firma = huella(oferta_id)
        # 1. Reintento con la misma clave o postulación repetida: se responde sin llamar a gRPC.
        with self.pool.connection() as con:
            previa = self._previa(con, usuario.id, clave, firma, oferta_id)
        if previa is not None:
            return previa, False

        # 2. Validaciones remotas fuera de la transacción para no retener conexiones ni candados.
        try:
            elegibilidad = self.clientes.verificar_elegibilidad(usuario.id, oferta_id, correlation_id)
            if not elegibilidad["elegible"]:
                raise AccesoDenegado(detalle("graduadoId", elegibilidad["motivo"]))
            vacante = self.clientes.verificar_vacante(oferta_id, correlation_id)
        except DependenciaCaida as error:
            logger.error("Dependencia no disponible al postular: %s correlation_id=%s", error, correlation_id)
            raise DependenciaNoDisponible(detalle("dependencia", f"{error.servicio} no responde.")) from None
        if not vacante["existe"]:
            raise NoEncontrado(detalle("ofertaId", vacante["motivo"] or "La oferta no existe."))
        if not vacante["disponible"]:
            raise Conflicto(detalle("ofertaId", vacante["motivo"] or "La oferta no admite postulaciones."))

        # 3. Registro atómico: postulación, historial, clave de idempotencia y evento en la outbox.
        with self.pool.connection() as con:
            base_datos.bloquear_graduado(con, usuario.id)
            previa = self._previa(con, usuario.id, clave, firma, oferta_id)
            if previa is not None:
                return previa, False
            fila = base_datos.insertar(
                con, usuario.id, oferta_id, uuid.UUID(vacante["empresa_id"]), elegibilidad["carrera"]
            )
            cambio = base_datos.agregar_historial(con, fila["id"], "ENVIADA", usuario.id, "GRADUADO")
            base_datos.guardar_clave(con, usuario.id, clave, firma, fila["id"])
            base_datos.guardar_evento(con, eventos.postulacion_registrada(fila, correlation_id))
        self.aviso_eventos()
        return a_postulacion(fila, [{"estado": "ENVIADA", "cambiado_en": cambio["cambiado_en"]}]), True

    def _previa(self, con, graduado_id, clave, firma: str, oferta_id):
        registro = base_datos.buscar_clave(con, graduado_id, clave)
        if registro is not None:
            if registro["huella"] != firma:
                raise Conflicto(detalle("Idempotency-Key", "La clave ya se usó con otro cuerpo."))
            return self._detalle(con, registro["postulacion_id"])
        if base_datos.buscar_por_oferta(con, graduado_id, oferta_id) is not None:
            raise Conflicto(detalle("ofertaId", "Ya existe una postulación a esta oferta."))
        return None

    def _detalle(self, con, postulacion_id) -> dict:
        fila = base_datos.obtener(con, postulacion_id)
        return a_postulacion(fila, base_datos.historiales(con, [fila["id"]])[fila["id"]])

    # --------------------------------------------------------------- Consultas
    def listar(self, usuario: Usuario, filtros: dict, page: int, size: int) -> dict:
        with self.pool.connection() as con:
            filas, total = base_datos.listar(con, usuario.id, usuario.rol, filtros, size, (page - 1) * size)
            historial = base_datos.historiales(con, [f["id"] for f in filas])
        return {
            "contenido": [a_postulacion(f, historial[f["id"]]) for f in filas],
            "pagina": {
                "page": page,
                "size": size,
                "totalElementos": total,
                "totalPaginas": math.ceil(total / size),
            },
        }

    def obtener(self, usuario: Usuario, postulacion_id: uuid.UUID) -> dict:
        with self.pool.connection() as con:
            fila = base_datos.obtener(con, postulacion_id)
            if fila is None:
                raise NoEncontrado()
            if not self._puede_ver(usuario, fila):
                raise AccesoDenegado()
            return a_postulacion(fila, base_datos.historiales(con, [fila["id"]])[fila["id"]])

    @staticmethod
    def _puede_ver(usuario: Usuario, fila: dict) -> bool:
        return (
            usuario.rol == "ADMIN"
            or (usuario.rol == "GRADUADO" and fila["graduado_id"] == usuario.id)
            or (usuario.rol == "EMPRESA" and fila["empresa_id"] == usuario.id)
        )

    # ---------------------------------------------------------- Cambio de estado
    def cambiar_estado(self, usuario: Usuario, postulacion_id: uuid.UUID, nuevo: str,
                       correlation_id: str) -> dict:
        exigir_rol(usuario, "EMPRESA")
        with self.pool.connection() as con:
            fila = base_datos.obtener(con, postulacion_id, bloquear=True)
            if fila is None:
                raise NoEncontrado()
            if fila["empresa_id"] != usuario.id:
                raise AccesoDenegado()
            anterior = fila["estado"]
            if nuevo not in TRANSICIONES[anterior]:
                raise Conflicto(detalle("estado", f"No se permite pasar de {anterior} a {nuevo}."))
            fila = base_datos.cambiar_estado(con, postulacion_id, nuevo)
            cambio = base_datos.agregar_historial(con, postulacion_id, nuevo, usuario.id, "EMPRESA")
            base_datos.guardar_evento(con, eventos.postulacion_estado_cambiado(
                fila, anterior, usuario.id, "EMPRESA", cambio["cambiado_en"], correlation_id
            ))
            respuesta = a_postulacion(fila, base_datos.historiales(con, [fila["id"]])[fila["id"]])
        self.aviso_eventos()
        return respuesta

    # ------------------------------------------------------ Saga oferta.cerrada
    def cerrar_por_oferta(self, evento: dict) -> bool:
        """oferta.cerrada: cierra las postulaciones abiertas de la oferta (saga coreografiada).

        Devuelve False si el evento ya se había aplicado (RabbitMQ entrega al menos una vez).
        """
        payload = evento["payload"]
        oferta_id = uuid.UUID(payload["ofertaId"])
        actor_id = uuid.UUID(payload["cerradaPor"])
        correlation_id = str(uuid.UUID(evento["correlationId"]))
        with self.pool.connection() as con:
            if not base_datos.registrar_evento(con, uuid.UUID(evento["eventId"]), evento["eventType"]):
                return False
            cerradas = 0
            for fila in base_datos.abiertas_de_oferta(con, oferta_id):
                anterior = fila["estado"]
                fila = base_datos.cambiar_estado(con, fila["id"], "CERRADA")
                cambio = base_datos.agregar_historial(con, fila["id"], "CERRADA", actor_id, "SAGA_OFERTA_CERRADA")
                base_datos.guardar_evento(con, eventos.postulacion_estado_cambiado(
                    fila, anterior, actor_id, "SAGA_OFERTA_CERRADA", cambio["cambiado_en"], correlation_id
                ))
                cerradas += 1
        logger.info("Saga oferta.cerrada %s: %s postulaciones cerradas", oferta_id, cerradas)
        if cerradas:
            self.aviso_eventos()
        return True
