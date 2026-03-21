-- Gmail OAuth token storage
-- Stores per-user access/refresh tokens for connected Google accounts.
-- The backend service role key bypasses RLS for server-side reads/writes.
-- RLS protects against any direct client-side access.

CREATE TABLE IF NOT EXISTS user_oauth_tokens (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       TEXT NOT NULL,
    provider      TEXT NOT NULL DEFAULT 'gmail',
    access_token  TEXT NOT NULL,
    refresh_token TEXT,
    expires_at    TIMESTAMPTZ NOT NULL,
    created_at    TIMESTAMPTZ DEFAULT now(),
    updated_at    TIMESTAMPTZ DEFAULT now(),
    UNIQUE (user_id, provider)
);

ALTER TABLE user_oauth_tokens ENABLE ROW LEVEL SECURITY;

CREATE POLICY "user_oauth_tokens_owner"
    ON user_oauth_tokens
    FOR ALL
    USING (user_id = auth.uid()::text);
