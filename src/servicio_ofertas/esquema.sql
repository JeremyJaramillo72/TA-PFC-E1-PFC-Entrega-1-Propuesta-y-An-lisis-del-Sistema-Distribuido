-- bd_ofertas: base exclusiva de servicio-ofertas (ADR-003)
CREATE TABLE IF NOT EXISTS ofertas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    -- Nulo solo en ofertas EXTERNA importadas por servicio-ingesta (RF-10).
    empresa_id      UUID,
    titulo          TEXT NOT NULL CHECK (char_length(titulo) BETWEEN 5 AND 120),
    descripcion     TEXT NOT NULL CHECK (char_length(descripcion) BETWEEN 10 AND 4000),
    carrera         TEXT NOT NULL,
    requisitos      TEXT[] NOT NULL CHECK (cardinality(requisitos) BETWEEN 1 AND 30),
    ubicacion       TEXT NOT NULL,
    modalidad       TEXT NOT NULL CHECK (modalidad IN ('PRESENCIAL', 'REMOTO', 'HIBRIDO')),
    origen          TEXT NOT NULL CHECK (origen IN ('INTERNA', 'EXTERNA')),
    estado          TEXT NOT NULL DEFAULT 'PENDIENTE_VALIDACION'
                    CHECK (estado IN ('PENDIENTE_VALIDACION', 'APROBADA', 'RECHAZADA', 'CERRADA')),
    fecha_cierre    DATE NOT NULL,
    fuente          TEXT,
    enlace_original TEXT,
    creada_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizada_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_ofertas_origen CHECK (
        (origen = 'INTERNA' AND empresa_id IS NOT NULL AND fuente IS NULL AND enlace_original IS NULL)
        OR (origen = 'EXTERNA' AND empresa_id IS NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_ofertas_estado_cierre ON ofertas (estado, fecha_cierre);
CREATE INDEX IF NOT EXISTS idx_ofertas_empresa ON ofertas (empresa_id);
CREATE INDEX IF NOT EXISTS idx_ofertas_creada ON ofertas (creada_en DESC, id);

-- Dictámenes del administrador (RF-09). Se conservan todos como historial.
CREATE TABLE IF NOT EXISTS revisiones (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    oferta_id    UUID NOT NULL REFERENCES ofertas (id),
    decision     TEXT NOT NULL CHECK (decision IN ('APROBADA', 'RECHAZADA')),
    motivo       TEXT CHECK (motivo IS NULL OR char_length(motivo) <= 500),
    revisada_por UUID NOT NULL,
    revisada_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_revisiones_motivo CHECK (decision = 'APROBADA' OR char_length(motivo) >= 5)
);

CREATE INDEX IF NOT EXISTS idx_revisiones_oferta ON revisiones (oferta_id, revisada_en);

-- Outbox transaccional (docs/eventos/README.md): el evento se guarda en la misma
-- transacción que el cambio de la oferta y un proceso aparte lo publica en RabbitMQ.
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
