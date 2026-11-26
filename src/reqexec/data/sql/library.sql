-- Esquema de la biblioteca de requisitos de ReqExec (v1).
-- SQL estándar; se ejecuta en SQLite al abrir la biblioteca (idempotente: IF NOT EXISTS).
-- Para PostgreSQL: seq -> GENERATED ALWAYS AS IDENTITY, TEXT -> TEXT/TIMESTAMPTZ.

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);

-- Identidad estable de cada requisito (ISO/IEC/IEEE 29148: identificación única).
CREATE TABLE IF NOT EXISTS requirement (
    seq        INTEGER PRIMARY KEY,          -- orden de alta (preserva el orden del origen)
    uid        TEXT NOT NULL UNIQUE,         -- identificador del requisito (REQ-OP-001)
    created_at TEXT NOT NULL
);

-- Revisiones inmutables. record_json es el RequirementRecord canónico completo; el resto de
-- columnas está desnormalizado para poder consultar sin decodificar JSON.
CREATE TABLE IF NOT EXISTS requirement_version (
    uid           TEXT    NOT NULL REFERENCES requirement(uid),
    revision      INTEGER NOT NULL,
    content_hash  TEXT    NOT NULL,          -- SHA-256 del contenido canónico
    record_json   TEXT    NOT NULL,
    status        TEXT    NOT NULL,
    text          TEXT    NOT NULL,
    pattern       TEXT,
    source_format TEXT,
    source_uri    TEXT,
    native_id     TEXT,
    created_at    TEXT    NOT NULL,
    author        TEXT,
    PRIMARY KEY (uid, revision)
);

-- Líneas base: instantáneas inmutables con nombre.
CREATE TABLE IF NOT EXISTS baseline (
    name        TEXT PRIMARY KEY,
    description TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS baseline_item (
    baseline TEXT    NOT NULL REFERENCES baseline(name),
    uid      TEXT    NOT NULL,
    revision INTEGER NOT NULL,
    PRIMARY KEY (baseline, uid),
    FOREIGN KEY (uid, revision) REFERENCES requirement_version(uid, revision)
);

-- Trazabilidad (DERIVES_FROM, CONSTRAINS, REFINES) de la última revisión.
CREATE TABLE IF NOT EXISTS trace_link (
    src  TEXT NOT NULL,
    kind TEXT NOT NULL,
    dst  TEXT NOT NULL,
    PRIMARY KEY (src, kind, dst)
);

-- Evidencias de verificación ligadas a una revisión concreta y a la versión del dominio.
CREATE TABLE IF NOT EXISTS verification_result (
    id             INTEGER PRIMARY KEY,
    uid            TEXT    NOT NULL,
    revision       INTEGER NOT NULL,
    domain         TEXT    NOT NULL,
    verdict        TEXT    NOT NULL,
    explanation    TEXT,
    plan_json      TEXT,
    plan_validated INTEGER NOT NULL DEFAULT 0,
    planner        TEXT,
    created_at     TEXT    NOT NULL,
    FOREIGN KEY (uid, revision) REFERENCES requirement_version(uid, revision)
);

CREATE INDEX IF NOT EXISTS idx_version_status ON requirement_version(status);
CREATE INDEX IF NOT EXISTS idx_result_uid ON verification_result(uid, revision);
