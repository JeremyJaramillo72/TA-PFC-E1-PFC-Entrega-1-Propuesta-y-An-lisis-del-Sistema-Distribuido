# ==============================================================================
# Dockerfile multi-stage — servicio-reportes (ADR-003, ADR-004, ADR-005)
# Responsabilidad: auditoría append-only y proyecciones CQRS de empleabilidad.
# Contexto de construcción: raíz del repositorio (`.`)
# ==============================================================================

# --- Etapa 1: construcción aislada de dependencias en entorno virtual ---
FROM python:3.12-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY src/servicio_reportes/ /build/servicio_src/
RUN if [ -f /build/servicio_src/requirements.txt ]; then \
      pip install --no-cache-dir -r /build/servicio_src/requirements.txt; \
    else \
      pip install --no-cache-dir \
        "fastapi>=0.115" \
        "uvicorn>=0.30" \
        "psycopg[binary,pool]>=3.2" \
        "PyJWT[crypto]>=2.9" \
        "pika>=1.3.2"; \
    fi

# --- Etapa 2: imagen de ejecución liviana sin usuario root ---
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="bolsa-uteq-servicio-reportes" \
      org.opencontainers.image.description="Microservicio CQRS de auditoría inmutable e indicadores de empleabilidad UTEQ"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PORT=8005

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /var/run/bolsa-secrets \
    && chown appuser:appuser /var/run/bolsa-secrets \
    && chmod 755 /var/run/bolsa-secrets

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY src/servicio_reportes ./src/servicio_reportes

USER appuser

EXPOSE 8005

HEALTHCHECK --interval=10s --timeout=4s --retries=6 --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8005/health', timeout=3).read()" || exit 1

CMD ["python", "-m", "uvicorn", "servicio_reportes.app:crear_app", "--factory", "--app-dir", "/app/src", "--host", "0.0.0.0", "--port", "8005"]
