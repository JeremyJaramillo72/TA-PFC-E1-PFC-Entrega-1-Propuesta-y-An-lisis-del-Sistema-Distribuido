"""Consumidor de eventos de RabbitMQ con cola durable, deduplicación y DLQ (docs/eventos).

Escucha postulacion.registrada en q.perfiles.eventos. Un mensaje mal formado o que falla
INTENTOS_MAXIMOS veces se desvía a bolsa.eventos.dlx (cola q.perfiles.dlq) sin detener la cola.
"""
import json
import logging
import threading
import uuid

import pika
from psycopg import Error as ErrorBaseDatos
from psycopg_pool import PoolTimeout

from .config import Configuracion

logger = logging.getLogger("servicio_perfiles.consumidor")

COLA = "q.perfiles.eventos"
COLA_DLQ = "q.perfiles.dlq"
INTENTOS_MAXIMOS = 5
ESPERA_MIN, ESPERA_MAX = 1.0, 30.0
ACK, REINTENTAR, DESCARTAR = "ack", "reintentar", "descartar"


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


def declarar_topologia(canal, exchange: str, cola: str, cola_dlq: str, claves) -> None:
    dlx = f"{exchange}.dlx"
    canal.exchange_declare(exchange=exchange, exchange_type="topic", durable=True)
    canal.exchange_declare(exchange=dlx, exchange_type="topic", durable=True)
    canal.queue_declare(queue=cola_dlq, durable=True)
    canal.queue_bind(queue=cola_dlq, exchange=dlx, routing_key=cola)
    canal.queue_declare(queue=cola, durable=True, arguments={
        "x-dead-letter-exchange": dlx,
        "x-dead-letter-routing-key": cola,
    })
    for clave in claves:
        canal.queue_bind(queue=cola, exchange=exchange, routing_key=clave)


class Consumidor:
    """Hilo que consume una cola y entrega cada evento válido a su manejador."""

    def __init__(self, config: Configuracion, manejadores: dict, cola=COLA, cola_dlq=COLA_DLQ,
                 fabrica_conexion=None):
        self.exchange = config.rabbit_exchange
        self.manejadores = manejadores
        self.cola, self.cola_dlq = cola, cola_dlq
        self.fabrica = fabrica_conexion or (lambda: conexion_rabbit(config))
        self._intentos: dict[str, int] = {}
        self._parar = threading.Event()
        self._hilo = None

    def iniciar(self) -> None:
        self._hilo = threading.Thread(target=self._bucle, name=f"consumidor-{self.cola}", daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._parar.set()
        if self._hilo:
            self._hilo.join(timeout=5)

    def procesar(self, cuerpo: bytes) -> str:
        """Aplica un mensaje y decide qué responder a RabbitMQ. No lanza excepciones."""
        try:
            evento = json.loads(cuerpo)
            evento_id = str(uuid.UUID(evento["eventId"]))
            manejador = self.manejadores[evento["eventType"]]
        except (ValueError, KeyError, TypeError):
            logger.warning("Mensaje mal formado en %s; se envía a %s", self.cola, self.cola_dlq)
            return DESCARTAR
        try:
            aplicado = manejador(evento)
        except (ErrorBaseDatos, PoolTimeout) as error:
            intentos = self._intentos.get(evento_id, 0) + 1
            self._intentos[evento_id] = intentos
            logger.warning("Evento %s falló (%s), intento %s de %s",
                           evento_id, type(error).__name__, intentos, INTENTOS_MAXIMOS)
            if intentos < INTENTOS_MAXIMOS:
                return REINTENTAR
            self._intentos.pop(evento_id, None)
            return DESCARTAR
        except (ValueError, KeyError, TypeError):
            logger.warning("Evento %s con payload inválido; se envía a %s", evento_id, self.cola_dlq)
            return DESCARTAR
        self._intentos.pop(evento_id, None)
        logger.info("Evento %s %s (%s)", evento["eventType"], evento_id,
                    "aplicado" if aplicado else "duplicado, ignorado")
        return ACK

    def _bucle(self) -> None:
        espera = ESPERA_MIN
        while not self._parar.is_set():
            conexion = None
            try:
                conexion = self.fabrica()
                canal = conexion.channel()
                declarar_topologia(canal, self.exchange, self.cola, self.cola_dlq, self.manejadores)
                canal.basic_qos(prefetch_count=10)
                logger.info("Consumiendo %s", self.cola)
                espera = ESPERA_MIN
                for metodo, _propiedades, cuerpo in canal.consume(self.cola, inactivity_timeout=1):
                    if self._parar.is_set():
                        break
                    if metodo is None:
                        continue
                    decision = self.procesar(cuerpo)
                    if decision == ACK:
                        canal.basic_ack(metodo.delivery_tag)
                    elif decision == REINTENTAR:
                        # Espera creciente antes de devolver el mensaje a la cola.
                        self._parar.wait(min(2 ** self._intentos.get(self._id(cuerpo), 1), ESPERA_MAX))
                        canal.basic_nack(metodo.delivery_tag, requeue=True)
                    else:
                        canal.basic_nack(metodo.delivery_tag, requeue=False)
            except (pika.exceptions.AMQPError, OSError) as error:
                logger.warning("RabbitMQ no disponible (%s); se reintentará", type(error).__name__)
                self._parar.wait(espera)
                espera = min(espera * 2, ESPERA_MAX)
            finally:
                if conexion is not None and conexion.is_open:
                    try:
                        conexion.close()
                    except (pika.exceptions.AMQPError, OSError):
                        pass

    @staticmethod
    def _id(cuerpo: bytes) -> str:
        try:
            return str(uuid.UUID(json.loads(cuerpo)["eventId"]))
        except (ValueError, KeyError, TypeError):
            return ""
