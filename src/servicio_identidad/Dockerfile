# ==============================================================================
# Dockerfile multi-stage — servicio-identidad (ADR-005, ADR-006)
# Responsabilidad: autenticación Argon2id, emisión/rotación JWT RS256 y JWKS.
# Contexto de construcción: raíz del repositorio (`.`)
# ==============================================================================

# --- Etapa 1: construcción aislada de dependencias en entorno virtual ---
FROM python:3.12-slim AS builder

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY src/servicio_identidad/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# --- Etapa 2: imagen de ejecución liviana sin usuario root ---
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="bolsa-uteq-servicio-identidad" \
      org.opencontainers.image.description="Microservicio de identidad, credenciales Argon2id y emisión JWT RS256"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PORT=8001

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY src/servicio_identidad ./src/servicio_identidad

# Directorios para claves RSA efímeras en desarrollo (privada 0700, pública 0755)
RUN mkdir -p /var/run/bolsa-secrets /var/run/bolsa-private \
    && chown appuser:appuser /var/run/bolsa-secrets /var/run/bolsa-private \
    && chmod 755 /var/run/bolsa-secrets \
    && chmod 700 /var/run/bolsa-private

USER appuser

EXPOSE 8001

HEALTHCHECK --interval=10s --timeout=4s --retries=6 --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3).read()" || exit 1

CMD ["python", "-m", "uvicorn", "servicio_identidad.app:crear_app", "--factory", "--app-dir", "/app/src", "--host", "0.0.0.0", "--port", "8001"]
