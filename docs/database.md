# Garvis — Database Reference

## Supabase (Postgres + pgvector)

Used for: auth, long-term memory, usage/billing plans.

### Running Migrations

```bash
cd backend
pip install psycopg2-binary
$env:DATABASE_URL="postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres"
python run_migration.py
```

Runs all `.sql` files in `supabase/migrations/` alphabetically. Safe to re-run (IF NOT EXISTS guards throughout).

---

## Tables

### `user_memories`

Long-term semantic memory. Each row is a fact extracted from conversation.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | auto-generated |
| `user_id` | TEXT | Supabase auth user ID |
| `content` | TEXT | The fact text |
| `embedding` | VECTOR(1536) | OpenAI text-embedding-3-small |
| `metadata` | JSONB | arbitrary context |
| `created_at` | TIMESTAMPTZ | auto |

**Indexes:**
- `user_id` btree index for fast user filtering
- IVFFlat index on `embedding` (only created when table has ≥100 rows to avoid empty-table failure)

**RPC:** `match_user_memories(query_embedding vector, p_user_id text, match_count int)`
Returns rows sorted by cosine similarity (1 - embedding <=> query_embedding).

---

### `user_plans`

Billing and usage tracking. One row per user.

| Column | Type | Default | Notes |
|--------|------|---------|-------|
| `user_id` | TEXT PK | | Supabase auth user ID |
| `plan` | TEXT | `'free'` | `'free'` or `'pro'` |
| `stripe_customer_id` | TEXT | NULL | |
| `stripe_subscription_id` | TEXT | NULL | |
| `voice_seconds_used` | INTEGER | 0 | Resets on `reset_at` |
| `voice_seconds_limit` | INTEGER | 1200 | 1200=free (20min/day), 18000=pro (300min/month) |
| `doc_count` | INTEGER | 0 | Total uploaded |
| `doc_limit` | INTEGER | 3 | 3=free, 50=pro |
| `reset_at` | TIMESTAMPTZ | | Next reset date |
| `created_at` | TIMESTAMPTZ | now() | |
| `updated_at` | TIMESTAMPTZ | now() | |

**Indexes:**
- Primary key on `user_id`
- `stripe_customer_id` index (for webhook lookups by customer)

---

### `sessions`

Session metadata (created per voice session).

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | Session ID from browser |
| `user_id` | TEXT | |
| `started_at` | TIMESTAMPTZ | |
| `ended_at` | TIMESTAMPTZ | NULL until session ends |
| `turn_count` | INTEGER | |

---

## RPC Functions

### `match_user_memories`

```sql
match_user_memories(
  query_embedding vector(1536),
  p_user_id text,
  match_count int DEFAULT 5
) RETURNS TABLE(id uuid, content text, metadata jsonb, similarity float)
```

Cosine similarity search filtered by user_id. Used by `LongTermMemory.recall()`.

### `increment_voice_seconds`

```sql
increment_voice_seconds(p_user_id text, p_seconds int)
RETURNS void
```

Atomic: tries `UPDATE user_plans SET voice_seconds_used = voice_seconds_used + p_seconds`. Falls back to INSERT if row doesn't exist. Called from `increment_voice_usage()` in `usage.py`.

---

## Migration Files

| File | Contents |
|------|----------|
| `001_initial.sql` | pgvector extension, `user_memories`, `user_plans`, `sessions` tables + IVFFlat index + `match_user_memories` RPC |
| `002_add_doc_count.sql` | Adds `doc_count` and `doc_limit` columns to `user_plans` |
| `003_usage_rpc.sql` | `increment_voice_seconds` RPC + `stripe_customer_id` index |
| `004_gmail_tokens.sql` | `user_oauth_tokens` table with RLS |

### `user_oauth_tokens`

Per-user OAuth tokens for connected third-party accounts (currently Gmail).

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | auto-generated |
| `user_id` | TEXT | localStorage UUID (matches voice pipeline identity) |
| `provider` | TEXT | `'gmail'` |
| `access_token` | TEXT | short-lived (1hr), auto-refreshed before use |
| `refresh_token` | TEXT | long-lived, used to get new access tokens |
| `expires_at` | TIMESTAMPTZ | refreshed when within 60s of expiry |
| `created_at` | TIMESTAMPTZ | auto |
| `updated_at` | TIMESTAMPTZ | updated on each refresh |

**Unique constraint:** `(user_id, provider)` — one token row per user per provider.
**RLS:** Enabled. Backend uses service_role key (bypasses RLS). Direct client access blocked.

> ⚠️ `user_id` here is the localStorage UUID, not Supabase `auth.uid()`. The RLS policy exists for defence-in-depth but the primary protection is server-side-only access.

---

## Qdrant (Vector DB for Documents)

Used for: document chunk storage and retrieval.

**Collection:** `garvis_documents`
**Vector size:** 1536 (OpenAI text-embedding-3-small)
**Distance:** Cosine
**Auto-created** on first document upload.

**Point payload schema:**
```json
{
  "user_id": "uuid",
  "doc_id": "uuid",
  "filename": "report.pdf",
  "text": "chunk content...",
  "chunk_index": 0
}
```

**Filtering:** All searches filter by `user_id` (keyword match) for user isolation.
**Batch size:** 100 points per upsert.
**Index:** `user_id` keyword payload index for efficient filtering.

---

## Upstash Redis (Short-Term Session Memory)

**Key format:** `session:{session_id}:turns`
**Type:** Redis List (LPUSH / LRANGE)
**TTL:** 24 hours
**Value:** JSON-encoded `{user: text, assistant: text}` pairs

Max turns retrieved per request: 20 (`get_turns(limit=20)`).

---

## Auth (Supabase Auth)

Supabase handles the auth layer. User IDs from Supabase Auth (`user.id`) are used as the universal namespace key across all storage systems (Qdrant, Redis, Supabase tables).

**OAuth callback URL:** `http://localhost:3000/auth/callback` (dev) — must be registered in:
1. Supabase → Authentication → URL Configuration → Redirect URLs
2. Google Cloud Console → OAuth 2.0 Client → Authorized redirect URIs: `https://[ref].supabase.co/auth/v1/callback`
