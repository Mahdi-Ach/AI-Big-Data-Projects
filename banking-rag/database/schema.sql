-- Extension vectorielle
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Utilisateurs
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'USER'
        CHECK (role IN ('USER', 'ADMIN')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- 2. Création du compte administrateur
-- pwd : testtest
INSERT INTO users (email, password_hash, role)
VALUES (
    'admin@gmail.com',
    '$argon2id$v=19$m=65536,t=3,p=4$zTsDyGIR6o3agWM9pAbPuA$x3yncNhexieBcSfgd9VXUY7iqYxlsHsM2x/oogfWCDA',
    'ADMIN'
)
ON CONFLICT (email) DO NOTHING;

-- 1. Documents sources
CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY
        CHECK (length(document_id) = 64),

    filename TEXT NOT NULL,
    institution TEXT NOT NULL,
    is_fictional BOOLEAN NOT NULL DEFAULT FALSE,
    source_type TEXT,
    document_version TEXT NOT NULL,
    document_status TEXT NOT NULL,
    valid_from DATE,
    valid_until DATE,
        replaced_by TEXT,

    -- Gestion des accès aux documents
    access_level TEXT NOT NULL DEFAULT 'PUBLIC'
        CHECK (access_level IN ('PUBLIC', 'ROLE', 'PRIVATE')),

    allowed_roles TEXT[] NOT NULL DEFAULT '{}',
    allowed_users UUID[] NOT NULL DEFAULT '{}',

    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,


    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Chunks documentaires
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY
        CHECK (length(chunk_id) = 64),

    document_id TEXT NOT NULL
        REFERENCES documents(document_id)
        ON DELETE CASCADE,

    content TEXT NOT NULL,

    chunk_type TEXT NOT NULL
        CHECK (chunk_type IN ('text', 'table')),

    page INTEGER NOT NULL CHECK (page > 0),
    section TEXT,

    chunk_index INTEGER,
    table_number INTEGER,
    row_index INTEGER,

    embedding VECTOR(384),

    search_vector TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('french', content)
    ) STORED,

    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- ==========================================
-- CONVERSATIONS ET MESSAGES
-- ==========================================

CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id UUID NOT NULL
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    title VARCHAR(200) NOT NULL DEFAULT 'Nouvelle conversation',

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    conversation_id UUID NOT NULL
        REFERENCES conversations(id)
        ON DELETE CASCADE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('USER', 'ASSISTANT')),

    content TEXT NOT NULL,

    sources JSONB NOT NULL DEFAULT '[]'::jsonb,
    warnings JSONB NOT NULL DEFAULT '[]'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index de recherche
CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
ON conversations(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
ON messages(conversation_id, created_at ASC);
-- 3. Index pour les recherches
CREATE INDEX IF NOT EXISTS idx_chunks_document_id
    ON chunks(document_id);

CREATE INDEX IF NOT EXISTS idx_chunks_search_vector
    ON chunks USING GIN(search_vector);

CREATE INDEX IF NOT EXISTS idx_chunks_metadata
    ON chunks USING GIN(metadata);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding
    ON chunks USING HNSW (embedding vector_cosine_ops);
