-- 001_init_schema.sql
-- Initial schema: extensions, core tables, and indexes

-- Extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Projects table
CREATE TABLE IF NOT EXISTS projects (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        TEXT UNIQUE NOT NULL,
    description TEXT,
    created_at  TIMESTAMPTZ DEFAULT now(),
    updated_at  TIMESTAMPTZ DEFAULT now()
);

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id   UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename     TEXT NOT NULL,
    file_hash    TEXT NOT NULL,
    page_count   INTEGER,
    status       TEXT DEFAULT 'pending',
    batch_id     UUID,
    created_at   TIMESTAMPTZ DEFAULT now(),
    UNIQUE(project_id, file_hash)
);

-- Chunks table with vector embeddings
CREATE TABLE IF NOT EXISTS chunks (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id  UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    project_id   UUID NOT NULL,
    content      TEXT NOT NULL,
    metadata     JSONB DEFAULT '{}',
    embedding    VECTOR(3072),
    chunk_index  INTEGER,
    page_number  INTEGER,
    created_at   TIMESTAMPTZ DEFAULT now()
);

-- Images extracted from PDFs
CREATE TABLE IF NOT EXISTS pdf_images (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id  UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    project_id   UUID NOT NULL,
    page_number  INTEGER,
    image_path   TEXT,
    caption      TEXT,
    embedding    VECTOR(3072),
    created_at   TIMESTAMPTZ DEFAULT now()
);

-- Chat history
CREATE TABLE IF NOT EXISTS chat_history (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id   UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    session_id   TEXT NOT NULL,
    role         TEXT NOT NULL,
    content      TEXT NOT NULL,
    sources      JSONB DEFAULT '[]',
    retrieval_ms INTEGER,
    created_at   TIMESTAMPTZ DEFAULT now()
);

-- ── Indexes ──────────────────────────────────────────────────────────────────
-- Vector index on chunks (requires data; created as IVFFlat)
-- Note: ivfflat requires at least 1 row; use a deferred approach or leave for post-seed
CREATE INDEX IF NOT EXISTS idx_chunks_project ON chunks (project_id);
CREATE INDEX IF NOT EXISTS idx_chunks_fts ON chunks
    USING gin(to_tsvector('english', content));
-- Nomic-embed-text uses 768 dimensions. lists = chunks / 1000, but minimum 1. For small tests, lists=1
CREATE INDEX idx_chunks_embedding ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 1);
CREATE INDEX IF NOT EXISTS idx_documents_project_status ON documents (project_id, status);
CREATE INDEX IF NOT EXISTS idx_chat_history_project ON chat_history (project_id, session_id);
