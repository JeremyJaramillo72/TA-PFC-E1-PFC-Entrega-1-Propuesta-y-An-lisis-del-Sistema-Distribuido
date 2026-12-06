-- bd_postulaciones: base exclusiva de servicio-postulaciones (ADR-003)

-- Un graduado postula una sola vez a cada oferta (RNF-05). empresa_id y carrera se copian
-- de las respuestas gRPC para filtrar por empresa y publicar los eventos sin otra consulta.
CREATE TABLE IF NOT EXISTS postulaciones (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    graduado_id    UUID NOT NULL,
    oferta_id      UUID NOT NULL,
    empresa_id     UUID NOT NULL,
    carrera        TEXT NOT NULL CHECK (char_length(carrera) BETWEEN 1 AND 100),
    estado         TEXT NOT NULL DEFAULT 'ENVIADA'
                   CHECK (estado IN ('ENVIADA', 'EN_REVISION', 'SELECCIONADA', 'CERRADA')),
    creada_en      TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_postulaciones_graduado_oferta UNIQUE (graduado_id, oferta_id)
);

CREATE INDEX IF NOT EXISTS idx_postulaciones_oferta ON postulaciones (oferta_id, estado);
CREATE INDEX IF NOT EXISTS idx_postulaciones_empresa ON postulaciones (empresa_id, creada_en);

CREATE TABLE IF NOT EXISTS historial_estados (
    id             BIGSERIAL PRIMARY KEY,
    postulacion_id UUID NOT NULL REFERENCES postulaciones (id) ON DELETE CASCADE,
    estado         TEXT NOT NULL,
    actor_id       UUID NOT NULL,
    origen         TEXT NOT NULL CHECK (origen IN ('GRADUADO', 'EMPRESA', 'SAGA_OFERTA_CERRADA')),
    cambiado_en    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_historial_postulacion ON historial_estados (postulacion_id, id);

-- Idempotency-Key por graduado: la huella es el SHA-256 del cuerpo normalizado.
CREATE TABLE IF NOT EXISTS claves_idempotencia (
    graduado_id    UUID NOT NULL,
    clave          UUID NOT NULL,
    huella         TEXT NOT NULL,
    postulacion_id UUID NOT NULL REFERENCES postulaciones (id) ON DELETE CASCADE,
    creada_en      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (graduado_id, clave)
);

-- Outbox transaccional (docs/eventos/README.md): el evento se guarda en la misma
-- transacción que el cambio de la postulación y un proceso aparte lo publica en RabbitMQ.
CREATE TABLE IF NOT EXISTS outbox_eventos (
    id           UUID PRIMARY KEY,
    tipo         TEXT NOT NULL,
    cuerpo       JSONB NOT NULL,
    creado_en    TIMESTAMPTZ NOT NULL DEFAULT now(),
    publicado_en TIMESTAMPTZ,
    intentos     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_outbox_pendientes ON outbox_eventos (creado_en)
    WHERE publicado_en IS NULL;

-- Deduplicación de eventos consumidos (oferta.cerrada).
CREATE TABLE IF NOT EXISTS eventos_procesados (
    event_id     UUID PRIMARY KEY,
    tipo         TEXT NOT NULL,
    procesado_en TIMESTAMPTZ NOT NULL DEFAULT now()
);
