# Catálogo de Eventos AMQP (RabbitMQ 3.13)

Contratos JSON Schema (`draft/2020-12`) de los eventos de dominio publicados por la plataforma **Bolsa de Empleos para Graduados UTEQ** (`ADR-004`).

## Topología del bróker

- **Bróker:** `RabbitMQ 3.13` (AMQP 0-9-1) con *publisher confirms* habilitados.
- **Exchange principal:** `bolsa.eventos` (tipo `topic`, `durable: true`).
- **Exchange de mensajes fallidos (DLX):** `bolsa.eventos.dlx` (tipo `topic`, `durable: true`).
- **Convención de *routing keys*:** `<dominio>.<accion>` en minúsculas (p. ej. `oferta.aprobada`, `postulacion.registrada`, `oferta.externa.importada`).

## Envoltura común de eventos

Todo mensaje publicado en `bolsa.eventos` usa el mismo sobre JSON para garantizar idempotencia y trazabilidad extremo a extremo (`RNF-05`, `RNF-06`):

| Campo | Tipo | Obligatorio | Descripción |
| :--- | :--- | :---: | :--- |
| `eventId` | `string` (`uuid`) | Sí | Identificador único del evento; se registra en `eventos_procesados` para deduplicación. |
| `eventType` | `string` | Sí | *Routing key* exacta publicada en `bolsa.eventos`. |
| `version` | `string` | Sí | Versión semántica corta del esquema (actual: `"1.0"`). |
| `occurredAt` | `string` (`date-time`) | Sí | Marca temporal UTC en formato ISO 8601 del hecho de dominio. |
| `correlationId` | `string` (`uuid`) | Sí | Valor de `X-Correlation-ID` propagado desde Kong Gateway. |
| `producer` | `string` | Sí | Microservicio que emitió el evento desde su tabla `outbox_eventos`. |
| `payload` | `object` | Sí | Carga útil específica del evento (`additionalProperties: false`). |

## Eventos, colas durables y consumidores

| Evento (*routing key*) | Productor | Consumidores y cola durable | Esquema JSON |
| :--- | :--- | :--- | :--- |
| `oferta.aprobada` | `servicio-ofertas` | `servicio-notificaciones` (`q.notificaciones`), `servicio-reportes` (`q.reportes`) | [`oferta_aprobada.schema.json`](oferta_aprobada.schema.json) |
| `oferta.cerrada` | `servicio-ofertas` | `servicio-postulaciones` (`q.postulaciones.ofertas`, saga coreografiada), `servicio-reportes` (`q.reportes`) | [`oferta_cerrada.schema.json`](oferta_cerrada.schema.json) |
| `oferta.externa.importada` | `servicio-ingesta` | `servicio-ofertas` (`q.ofertas.ingesta`) | [`oferta_externa_importada.schema.json`](oferta_externa_importada.schema.json) |
| `postulacion.registrada` | `servicio-postulaciones` | `servicio-perfiles` (`q.perfiles.eventos`), `servicio-notificaciones` (`q.notificaciones`), `servicio-reportes` (`q.reportes`) | [`postulacion_registrada.schema.json`](postulacion_registrada.schema.json) |
| `postulacion.estado_cambiado` | `servicio-postulaciones` | `servicio-notificaciones` (`q.notificaciones`), `servicio-reportes` (`q.reportes`) | [`postulacion_estado_cambiado.schema.json`](postulacion_estado_cambiado.schema.json) |
| `auditoria.registrada` | Servicios núcleo | `servicio-reportes` (`q.reportes`) | [`auditoria_registrada.schema.json`](auditoria_registrada.schema.json) |

## Garantía de entrega, reintentos y DLQ

1. **Outbox transaccional:** el productor persiste el cambio de dominio y el registro en `outbox_eventos` dentro de la misma transacción `PostgreSQL`; un publicador en segundo plano despacha hacia `bolsa.eventos` con confirmación del bróker.
2. **Consumidor caído:** las colas son durables con mensajes persistentes y `auto_ack=False`. Si un consumidor se detiene, RabbitMQ conserva los mensajes en disco y los entrega cuando el contenedor vuelve a estado saludable.
3. **Deduplicación y DLQ:** cada consumidor inserta `eventId` con restricción `UNIQUE` antes de aplicar efectos. Si un mensaje falla `5` intentos consecutivos con *backoff* exponencial, se desvía a `bolsa.eventos.dlx` (`q.<servicio>.dlq`) para inspección operativa sin detener la cola principal.

## Validación local

```bash
python -m json.tool docs/eventos/oferta_aprobada.schema.json > /dev/null
```
