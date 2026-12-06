-- bd_perfiles: base exclusiva de servicio-perfiles (ADR-003)

-- Padrón institucional de graduados. Nombre y carrera salen de aquí y no los edita el graduado.
-- Solo se usan códigos ficticios con formato GRAD-XXXX-NNN; nunca cédulas reales.
CREATE TABLE IF NOT EXISTS padron (
    correo          TEXT PRIMARY KEY CHECK (correo = lower(correo)),
    codigo          TEXT NOT NULL UNIQUE CHECK (codigo ~ '^GRAD(-[A-Z0-9]+)+$'),
    nombre_completo TEXT NOT NULL,
    carrera         TEXT NOT NULL,
    habilitado      BOOLEAN NOT NULL DEFAULT TRUE
);

-- graduado_id es el "sub" del JWT emitido por servicio-identidad.
CREATE TABLE IF NOT EXISTS perfiles (
    graduado_id     UUID PRIMARY KEY,
    correo          TEXT NOT NULL UNIQUE REFERENCES padron (correo),
    habilidades     TEXT[] NOT NULL DEFAULT '{}',
    disponible      BOOLEAN NOT NULL DEFAULT TRUE,
    cv              BYTEA,
    cv_subido_en    TIMESTAMPTZ,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizado_en  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (octet_length(cv) <= 5242880)
);

CREATE TABLE IF NOT EXISTS favoritos (
    graduado_id UUID NOT NULL,
    oferta_id   UUID NOT NULL,
    agregado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (graduado_id, oferta_id)
);

-- Una empresa solo ve el perfil y el CV de quienes postularon a sus ofertas.
-- Se llena al consumir postulacion.registrada.
CREATE TABLE IF NOT EXISTS accesos_empresa (
    empresa_id    UUID NOT NULL,
    graduado_id   UUID NOT NULL,
    otorgado_en   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (empresa_id, graduado_id)
);

-- Deduplicación de eventos consumidos desde RabbitMQ (docs/eventos/README.md).
CREATE TABLE IF NOT EXISTS eventos_procesados (
    event_id      UUID PRIMARY KEY,
    tipo          TEXT NOT NULL,
    procesado_en  TIMESTAMPTZ NOT NULL DEFAULT now()
);
