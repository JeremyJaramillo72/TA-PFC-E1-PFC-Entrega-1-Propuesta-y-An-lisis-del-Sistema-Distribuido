# ==============================================================================
# Dockerfile multi-stage — servicio-notificaciones (ADR-003, ADR-004, ADR-005)
# NOTA DE ALCANCE (TA-PFC-E2 -> E3): Contenedor placeholder en perfil `completo`.
# El consumidor SMTP/alertas está planificado para fases posteriores; en E2, si
# aún no existe `worker.py`, expone /health indicando estado PLACEHOLDER_E3.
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
      org.opencontainers.image.description="Placeholder E2 / Consumidor RabbitMQ de alertas laborales planificado para E3"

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

HEALTHCHECK --interval=15s --timeout=4s --retries=6 --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8007/health', timeout=3).read()" || exit 1

CMD ["sh", "-c", "if [ -f /app/src/servicio_notificaciones/worker.py ]; then exec python -m servicio_notificaciones.worker; else exec python -c \"import json; from http.server import BaseHTTPRequestHandler, HTTPServer; H=type('H',(BaseHTTPRequestHandler,),{'do_GET':lambda s:(s.send_response(200 if s.path=='/health' else 404),s.send_header('Content-Type','application/json'),s.end_headers(),s.wfile.write(json.dumps({'status':'PLACEHOLDER_E3','servicio':'servicio-notificaciones'}).encode()))[3],'log_message':lambda *a:None}); HTTPServer(('0.0.0.0',8007),H).serve_forever()\"; fi"]
