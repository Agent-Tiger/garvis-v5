-- Atomic voice seconds increment to avoid race conditions
CREATE OR REPLACE FUNCTION increment_voice_seconds(
    p_user_id TEXT,
    p_seconds  INTEGER
)
RETURNS VOID
LANGUAGE sql
AS $$
    UPDATE user_plans
    SET voice_seconds_used = voice_seconds_used + p_seconds,
        updated_at = NOW()
    WHERE user_id = p_user_id;

    -- Create row if doesn't exist
    INSERT INTO user_plans (user_id, voice_seconds_used)
    VALUES (p_user_id, p_seconds)
    ON CONFLICT (user_id) DO NOTHING;
$$;

-- Index for stripe customer lookup
CREATE INDEX IF NOT EXISTS user_plans_stripe_customer_idx
    ON user_plans (stripe_customer_id);
