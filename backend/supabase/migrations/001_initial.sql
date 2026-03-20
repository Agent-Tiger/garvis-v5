-- Enable pgvector extension (must be enabled in Supabase dashboard or via this migration)
CREATE EXTENSION IF NOT EXISTS vector;

-- ── Long-term memory ────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS user_memories (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     TEXT        NOT NULL,
    content     TEXT        NOT NULL,
    embedding   VECTOR(1536),
    metadata    JSONB       DEFAULT '{}',
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS user_memories_user_id_idx
    ON user_memories (user_id);

-- IVFFlat index for approximate nearest-neighbour search (cosine).
-- Rebuild with REINDEX after inserting > 10k rows.
-- IVFFlat requires at least `lists` rows to build meaningful centroids.
-- On a fresh (empty) deployment we skip creation and let it be created lazily
-- once data exists; the index name is reserved so re-running this migration
-- after rows are inserted is safe via the DO block below.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = 'user_memories_embedding_idx'
          AND n.nspname = 'public'
    ) THEN
        IF (SELECT COUNT(*) FROM user_memories) >= 100 THEN
            EXECUTE '
                CREATE INDEX user_memories_embedding_idx
                ON user_memories USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            ';
        END IF;
    END IF;
END
$$;

-- ── Semantic memory search RPC ──────────────────────────────────────────────
-- Called by LongTermMemory.recall() via supabase.rpc("match_user_memories", ...)

CREATE OR REPLACE FUNCTION match_user_memories(
    query_embedding VECTOR(1536),
    p_user_id       TEXT,
    match_count     INT DEFAULT 5
)
RETURNS TABLE (
    id         UUID,
    content    TEXT,
    similarity FLOAT
)
LANGUAGE sql STABLE
AS $$
    SELECT
        id,
        content,
        1 - (embedding <=> query_embedding) AS similarity
    FROM user_memories
    WHERE user_id = p_user_id
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$;

-- ── User plans / billing ────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS user_plans (
    user_id             TEXT        PRIMARY KEY,
    plan                TEXT        NOT NULL DEFAULT 'free',  -- 'free' | 'pro'
    stripe_customer_id  TEXT,
    stripe_sub_id       TEXT,
    voice_seconds_used  INTEGER     NOT NULL DEFAULT 0,
    voice_seconds_limit INTEGER     NOT NULL DEFAULT 1200,    -- 20 min free
    reset_at            TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '1 day'),
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

-- ── Session history ─────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS sessions (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     TEXT        NOT NULL,
    started_at  TIMESTAMPTZ DEFAULT NOW(),
    ended_at    TIMESTAMPTZ,
    turn_count  INTEGER     DEFAULT 0
);
