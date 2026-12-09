# ==============================================================================
# Dockerfile en varias etapas — servicio-ofertas (GA-SUM-03 / PE-U2, ADR-005)
# Contexto de construcción: raíz del repositorio (`.`)
# ==============================================================================

# --- Etapa 1: compilación de contratos Protobuf e instalación de dependencias ---
FROM python:3.12.8-slim-bookworm AS compilador

WORKDIR /build

# 1. Compilar proto/bolsa_uteq.proto en un entorno temporal que no pasa a ejecución
COPY proto/bolsa_uteq.proto /build/proto/bolsa_uteq.proto
RUN python -m venv /tmp/protoc-venv \
    && /tmp/protoc-venv/bin/pip install --no-cache-dir "grpcio-tools==1.68.1" "protobuf==5.29.2" \
    && mkdir -p /build/generated \
    && /tmp/protoc-venv/bin/python -m grpc_tools.protoc \
       -I/build/proto \
       --python_out=/build/generated \
       --grpc_python_out=/build/generated \
       /build/proto/bolsa_uteq.proto \
    && touch /build/generated/__init__.py

# 2. Copiar primero solo el archivo de dependencias para aprovechar la caché de capas
COPY src/servicio_ofertas/requirements.txt /build/requirements.txt
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r /build/requirements.txt

# --- Etapa 2: imagen liviana de ejecución con usuario sin privilegios ---
FROM python:3.12.8-slim-bookworm AS ejecucion

LABEL org.opencontainers.image.title="bolsa-uteq-servicio-ofertas" \
      org.opencontainers.image.description="Microservicio principal de ofertas laborales UTEQ"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/src:/app/src/generated" \
    PORT=8003 \
    GRPC_PORT=50052

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /var/run/bolsa-secrets \
    && chown appuser:appuser /var/run/bolsa-secrets \
    && chmod 755 /var/run/bolsa-secrets

WORKDIR /app

# Se copian los artefactos ya preparados antes del código para no invalidar capas previas
COPY --from=compilador /opt/venv /opt/venv
COPY --from=compilador /build/generated ./src/generated
COPY src/servicio_ofertas ./src/servicio_ofertas

USER appuser

EXPOSE 8003 50052

HEALTHCHECK --interval=10s --timeout=4s --retries=6 --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8003/health', timeout=3).read()" || exit 1

CMD ["python", "-m", "uvicorn", "servicio_ofertas.app:crear_app", "--factory", "--app-dir", "/app/src", "--host", "0.0.0.0", "--port", "8003"]
