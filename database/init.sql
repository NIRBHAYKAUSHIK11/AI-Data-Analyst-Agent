-- =====================================================================
-- AI Data Analyst Agent — database init
-- Creates the metadata schema (PostgreSQL). Run once on first boot.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Enums ----------------------------------------------------------------
CREATE TYPE user_role AS ENUM ('admin', 'analyst', 'viewer');
CREATE TYPE dataset_kind AS ENUM ('postgres', 'mysql', 'sqlite', 'sqlserver', 'demo');

-- Users -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    role            user_role NOT NULL DEFAULT 'viewer',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Datasets --------------------------------------------------------------
CREATE TABLE IF NOT EXISTS datasets (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(120) UNIQUE NOT NULL,
    description     TEXT,
    kind            dataset_kind NOT NULL,
    connection_url  TEXT,                       -- nullable for 'demo' kind
    owner_id        UUID REFERENCES users(id) ON DELETE SET NULL,
    is_demo         BOOLEAN NOT NULL DEFAULT FALSE,
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Conversations ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS conversations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dataset_id      UUID REFERENCES datasets(id) ON DELETE SET NULL,
    title           VARCHAR(255),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Messages --------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            VARCHAR(20) NOT NULL,         -- user | assistant | system
    content         TEXT NOT NULL,
    payload         JSONB,                       -- chart spec, SQL, etc.
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at);

-- Saved queries ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS saved_queries (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dataset_id      UUID REFERENCES datasets(id) ON DELETE SET NULL,
    name            VARCHAR(255) NOT NULL,
    question        TEXT NOT NULL,
    sql             TEXT NOT NULL,
    visualization   JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Reports ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    dataset_id      UUID REFERENCES datasets(id) ON DELETE SET NULL,
    title           VARCHAR(255) NOT NULL,
    summary         TEXT,
    content         JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_public       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Analytics logs --------------------------------------------------------
CREATE TABLE IF NOT EXISTS analytics_logs (
    id              BIGSERIAL PRIMARY KEY,
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    dataset_id      UUID REFERENCES datasets(id) ON DELETE SET NULL,
    question        TEXT,
    sql             TEXT,
    duration_ms     INT,
    row_count       INT,
    status          VARCHAR(20),
    error           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_logs_user_date ON analytics_logs(user_id, created_at DESC);
