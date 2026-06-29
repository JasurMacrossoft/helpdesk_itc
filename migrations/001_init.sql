-- Enable pgvector for semantic search
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Organizations
CREATE TABLE organizations (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tin         VARCHAR(20) UNIQUE NOT NULL,
    name        VARCHAR(255) NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Users (staff / helpdesk)
CREATE TABLE staff (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username      VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(255) NOT NULL,
    role          VARCHAR(20) NOT NULL DEFAULT 'agent' CHECK (role IN ('agent', 'admin')),
    is_active     BOOLEAN DEFAULT TRUE,
    created_at    TIMESTAMPTZ DEFAULT NOW()
);

-- Systems
CREATE TABLE systems (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(100) UNIQUE NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Tickets
CREATE TABLE tickets (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticket_number   SERIAL UNIQUE,
    org_tin         VARCHAR(20) NOT NULL REFERENCES organizations(tin) ON UPDATE CASCADE,
    employee_name   VARCHAR(255) NOT NULL,
    phone           VARCHAR(30),
    is_name         VARCHAR(100) NOT NULL,   -- ERP, CRM, etc.
    system_id       UUID REFERENCES systems(id) ON DELETE SET NULL,
    description     TEXT NOT NULL,
    language        VARCHAR(10) NOT NULL DEFAULT 'en',
    status          VARCHAR(20) NOT NULL DEFAULT 'open'
                        CHECK (status IN ('open','in_progress','resolved','closed')),
    telegram_chat_id BIGINT NOT NULL,
    assigned_to     UUID REFERENCES staff(id) ON DELETE SET NULL,
    resolved_by_user BOOLEAN,               -- NULL = not yet asked, TRUE/FALSE = user answer
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    closed_at       TIMESTAMPTZ
);

-- Messages (conversation thread per ticket)
CREATE TABLE messages (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticket_id   UUID NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    sender      VARCHAR(20) NOT NULL CHECK (sender IN ('user','agent','bot')),
    body        TEXT NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Solution knowledge base (vector store)
CREATE TABLE solutions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticket_id       UUID UNIQUE REFERENCES tickets(id) ON DELETE SET NULL,
    is_name         VARCHAR(100) NOT NULL,
    problem_summary TEXT NOT NULL,
    solution_text   TEXT NOT NULL,
    embedding       vector(1536),           -- OpenAI ada-002 or similar
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Audit log
CREATE TABLE audit_log (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    ticket_id   UUID REFERENCES tickets(id) ON DELETE SET NULL,
    actor       VARCHAR(100),
    action      VARCHAR(100) NOT NULL,
    detail      JSONB,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_tickets_status       ON tickets(status);
CREATE INDEX idx_tickets_org_tin      ON tickets(org_tin);
CREATE INDEX idx_tickets_assigned     ON tickets(assigned_to);
CREATE INDEX idx_tickets_created      ON tickets(created_at DESC);
CREATE INDEX idx_messages_ticket      ON messages(ticket_id, created_at);
CREATE INDEX idx_solutions_is_name    ON solutions(is_name);
CREATE INDEX idx_solutions_embedding  ON solutions USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_tickets_updated
    BEFORE UPDATE ON tickets
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
