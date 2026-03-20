-- Add document count tracking columns to user_plans
ALTER TABLE user_plans ADD COLUMN IF NOT EXISTS doc_count INTEGER NOT NULL DEFAULT 0;
ALTER TABLE user_plans ADD COLUMN IF NOT EXISTS doc_limit INTEGER NOT NULL DEFAULT 3;

-- Pro plan doc_limit is set via upgrade_user_to_pro() in usage.py (50 docs)
-- Free plan keeps the default of 3 docs
