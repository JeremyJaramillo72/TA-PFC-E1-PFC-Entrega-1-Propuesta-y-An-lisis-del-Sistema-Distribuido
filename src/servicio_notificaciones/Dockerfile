# ==============================================================================
# Dockerfile multi-stage — servicio-notificaciones (ADR-003, ADR-004, ADR-005)
# Responsabilidad: despacho asíncrono de alertas e idempotencia por id_evento.
# Contexto de construcción: raíz del repositorio (`.`)
# ==============================================================================

# --- Etapa 1: construcción aislada de dependencias en entorno virtual ---
FROM python:3.12-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY src/servicio_notificaciones/ /build/servicio_src/
RUN if [ -f /build/servicio_src/requirements.txt ]; then \
      pip install --no-cache-dir -r /build/servicio_src/requirements.txt; \
    else \
      pip install --no-cache-dir \
        "psycopg[binary,pool]>=3.2" \
        "pika>=1.3.2"; \
    fi

# --- Etapa 2: imagen de ejecución liviana sin usuario root ---
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="bolsa-uteq-servicio-notificaciones" \
      org.opencontainers.image.description="Consumidor RabbitMQ para alertas laborales y avisos de postulación con DLQ"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    HEALTH_PORT=8007

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY src/servicio_notificaciones ./src/servicio_notificaciones

USER appuser

EXPOSE 8007

HEALTHCHECK --interval=15s --timeout=4s --retries=6 --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8007/health', timeout=3).read()" || exit 1

CMD ["python", "-m", "servicio_notificaciones.worker"]
