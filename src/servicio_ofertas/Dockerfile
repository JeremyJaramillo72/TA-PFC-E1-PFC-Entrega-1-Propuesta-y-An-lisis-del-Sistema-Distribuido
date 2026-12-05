# ==============================================================================
# Dockerfile multi-stage — servicio-ofertas (ADR-003, ADR-004, ADR-005)
# Responsabilidad: ciclo de vida de vacantes, validación UTEQ y gRPC OfertaService.
# Contexto de construcción: raíz del repositorio (`.`)
# ==============================================================================

# --- Etapa 1: compilación de stubs Protobuf y entorno virtual descartable ---
FROM python:3.12-slim AS builder

WORKDIR /build

# Compilar proto/bolsa_uteq.proto en un venv temporal para no arrastrar grpcio-tools a runtime
COPY proto/bolsa_uteq.proto /build/proto/bolsa_uteq.proto
RUN python -m venv /tmp/protoc-venv \
    && /tmp/protoc-venv/bin/pip install --no-cache-dir "grpcio-tools>=1.68.1" "protobuf>=5.29.1" \
    && mkdir -p /build/generated \
    && /tmp/protoc-venv/bin/python -m grpc_tools.protoc \
       -I/build/proto \
       --python_out=/build/generated \
       --grpc_python_out=/build/generated \
       /build/proto/bolsa_uteq.proto \
    && touch /build/generated/__init__.py

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY src/servicio_ofertas/ /build/servicio_src/
RUN if [ -f /build/servicio_src/requirements.txt ]; then \
      pip install --no-cache-dir -r /build/servicio_src/requirements.txt; \
    else \
      pip install --no-cache-dir \
        "fastapi>=0.115" \
        "uvicorn>=0.30" \
        "psycopg[binary,pool]>=3.2" \
        "PyJWT[crypto]>=2.9" \
        "grpcio>=1.68.1" \
        "protobuf>=5.29.1" \
        "pika>=1.3.2"; \
    fi

# --- Etapa 2: imagen de ejecución liviana sin usuario root ---
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="bolsa-uteq-servicio-ofertas" \
      org.opencontainers.image.description="Microservicio de ofertas laborales, validación UTEQ y gRPC OfertaService"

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

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/generated ./src/generated
COPY src/servicio_ofertas ./src/servicio_ofertas

USER appuser

EXPOSE 8003 50052

HEALTHCHECK --interval=10s --timeout=4s --retries=6 --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8003/health', timeout=3).read()" || exit 1

CMD ["python", "-m", "uvicorn", "servicio_ofertas.app:crear_app", "--factory", "--app-dir", "/app/src", "--host", "0.0.0.0", "--port", "8003"]
