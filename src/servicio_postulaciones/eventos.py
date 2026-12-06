"""Eventos de dominio hacia RabbitMQ (bolsa.eventos) con outbox transaccional (ADR-004).

Los casos de uso solo guardan el evento en outbox_eventos dentro de su transacción. Este
módulo lo publica después con confirmación del bróker, de modo que una caída de RabbitMQ
no hace fallar la petición del usuario ni pierde el evento.
"""
import json
import logging
import threading
import uuid
from datetime import datetime, timezone

import pika
from psycopg import Error as ErrorBaseDatos
from psycopg_pool import PoolTimeout

from . import base_datos
from .config import Configuracion
from .esquemas import fecha_hora

logger = logging.getLogger("servicio_postulaciones.eventos")

PRODUCTOR = "servicio-postulaciones"
VERSION = "1.0"
LOTE = 50
ESPERA_MIN, ESPERA_MAX = 1.0, 30.0


def sobre(tipo: str, correlation_id: str, payload: dict) -> dict:
    """Envoltura común de docs/eventos/README.md."""
    return {
        "eventId": str(uuid.uuid4()),
        "eventType": tipo,
        "version": VERSION,
        "occurredAt": fecha_hora(datetime.now(timezone.utc)),
        "correlationId": correlation_id,
        "producer": PRODUCTOR,
        "payload": payload,
    }


def postulacion_registrada(postulacion: dict, correlation_id: str) -> dict:
    return sobre("postulacion.registrada", correlation_id, {
        "postulacionId": str(postulacion["id"]),
        "graduadoId": str(postulacion["graduado_id"]),
        "ofertaId": str(postulacion["oferta_id"]),
        "empresaId": str(postulacion["empresa_id"]),
        "estado": postulacion["estado"],
        "carrera": postulacion["carrera"],
        "registradaEn": fecha_hora(postulacion["creada_en"]),
    })


def postulacion_estado_cambiado(postulacion: dict, anterior: str, actor_id, origen: str,
                                cambiado_en, correlation_id: str) -> dict:
    return sobre("postulacion.estado_cambiado", correlation_id, {
        "postulacionId": str(postulacion["id"]),
        "graduadoId": str(postulacion["graduado_id"]),
        "ofertaId": str(postulacion["oferta_id"]),
        "estadoAnterior": anterior,
        "estadoNuevo": postulacion["estado"],
        "actorId": str(actor_id),
        "origenCambio": origen,
        "cambiadoEn": fecha_hora(cambiado_en),
    })


def conexion_rabbit(config: Configuracion) -> pika.BlockingConnection:
    return pika.BlockingConnection(pika.ConnectionParameters(
        host=config.rabbit_host,
        port=config.rabbit_puerto,
        credentials=pika.PlainCredentials(config.rabbit_usuario, config.rabbit_contrasena),
        connection_attempts=1,
        socket_timeout=3,
        blocked_connection_timeout=10,
        heartbeat=30,
    ))


class Publicador:
    """Hilo que lee outbox_eventos y publica cada evento con publisher confirms."""

    def __init__(self, config: Configuracion, pool, fabrica_conexion=None):
        self.exchange = config.rabbit_exchange
        self.pool = pool
        self.fabrica = fabrica_conexion or (lambda: conexion_rabbit(config))
        self._conexion = None
        self._canal = None
        self._parar = threading.Event()
        self._aviso = threading.Event()
        self._hilo = None

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._bucle, name="publicador-outbox", daemon=True)
        self._hilo.start()

    def avisar(self) -> None:
        """Adelanta la siguiente vuelta cuando un caso de uso acaba de guardar un evento."""
        self._aviso.set()

    def detener(self) -> None:
        self._parar.set()
        self._aviso.set()
        if self._hilo:
            self._hilo.join(timeout=5)
        self._cerrar()

    def _bucle(self) -> None:
        espera = ESPERA_MIN
        while not self._parar.is_set():
            try:
                if self.publicar_pendientes() == LOTE:
                    continue
                espera = ESPERA_MIN
            except (pika.exceptions.AMQPError, OSError, ErrorBaseDatos, PoolTimeout) as error:
                # El evento sigue en la outbox; se reintenta con espera exponencial.
                logger.warning("No se pudo publicar en RabbitMQ (%s); se reintentará", type(error).__name__)
                self._cerrar()
                espera = min(espera * 2, ESPERA_MAX)
            self._aviso.wait(espera)
            self._aviso.clear()

    def publicar_pendientes(self) -> int:
        """Publica un lote. Devuelve cuántos eventos quedaron confirmados por el bróker."""
        error, publicados = None, 0
        with self.pool.connection() as con:
            for fila in base_datos.eventos_pendientes(con, LOTE):
                try:
                    self._publicar(self._obtener_canal(), fila)
                except (pika.exceptions.AMQPError, OSError) as e:
                    base_datos.sumar_intento(con, fila["id"])
                    error = e
                    break
                base_datos.marcar_publicado(con, fila["id"])
                publicados += 1
        # Se lanza fuera del bloque para que la transacción confirme lo ya publicado.
        if error:
            raise error
        return publicados

    def _obtener_canal(self):
        if self._canal is None or self._canal.is_closed:
            self._conexion = self.fabrica()
            canal = self._conexion.channel()
            canal.confirm_delivery()
            canal.exchange_declare(exchange=self.exchange, exchange_type="topic", durable=True)
            self._canal = canal
        return self._canal

    def _publicar(self, canal, fila: dict) -> None:
        cuerpo = fila["cuerpo"]
        canal.basic_publish(
            exchange=self.exchange,
            routing_key=fila["tipo"],
            body=json.dumps(cuerpo, ensure_ascii=False).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
                message_id=cuerpo["eventId"],
                correlation_id=cuerpo["correlationId"],
                type=fila["tipo"],
                app_id=PRODUCTOR,
            ),
        )

    def _cerrar(self) -> None:
        conexion, self._conexion, self._canal = self._conexion, None, None
        if conexion is not None and conexion.is_open:
            try:
                conexion.close()
            except (pika.exceptions.AMQPError, OSError):
                pass
