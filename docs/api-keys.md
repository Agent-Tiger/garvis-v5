# Garvis — API Keys Reference

All backend keys live in `backend/.env`. Frontend keys in `frontend/.env.local`. Missing optional keys degrade gracefully — features silently no-op.

---

## Backend (`backend/.env`)

### Phase 1 — Voice (required)

| Key | Service | Purpose |
|-----|---------|---------|
| `DEEPGRAM_API_KEY` | Deepgram | STT via REST (`nova-2` model) |
| `GEMINI_API_KEY` | Google AI | LLM responses, intent classification, memory extraction |
| `CARTESIA_API_KEY` | Cartesia | TTS (`sonic-2`, streaming SSE, default provider) |
| `ELEVENLABS_API_KEY` | ElevenLabs | TTS (`eleven_flash_v2_5`, streaming PCM, optional) |

### Phase 2 — Web Search

| Key | Service | Purpose |
|-----|---------|---------|
| `TAVILY_API_KEY` | Tavily | Primary web search |
| `EXA_API_KEY` | Exa | Secondary web search (runs parallel with Tavily) |

Both optional — if only one is set, only that provider runs. If neither, `web_search` intent falls through to general Gemini.

### Phase 3 — Document RAG

| Key | Service | Purpose |
|-----|---------|---------|
| `OPENAI_API_KEY` | OpenAI | Embeddings (`text-embedding-3-small`, 1536-dim) |
| `QDRANT_URL` | Qdrant Cloud | Vector DB for document chunks |
| `QDRANT_API_KEY` | Qdrant Cloud | Auth (not needed for local Qdrant) |

All three required together for document upload and `document_qa` intent.

### Phase 4 — Memory

| Key | Service | Purpose |
|-----|---------|---------|
| `SUPABASE_URL` | Supabase | Long-term memory (pgvector), usage plans, auth |
| `SUPABASE_KEY` | Supabase | Service role key for server-side operations |
| `UPSTASH_REDIS_URL` | Upstash Redis | Short-term session memory (24h TTL) |
| `UPSTASH_REDIS_TOKEN` | Upstash Redis | Auth token |

Supabase memory also requires `OPENAI_API_KEY` (for embedding recall queries).

### Phase 5 — Financial Data

| Key | Service | Purpose |
|-----|---------|---------|
| `POLYGON_API_KEY` | Polygon.io | Live stock prices (`financial_data` intent) |

**Status: NOT SET.** Without it, financial questions use Gemini's training data (no live prices).

### Phase 6 — Gmail Integration

| Key | Service | Purpose |
|-----|---------|---------|
| `GMAIL_CLIENT_ID` | Google Cloud Console | OAuth client ID |
| `GMAIL_CLIENT_SECRET` | Google Cloud Console | OAuth client secret (keep server-side only) |
| `GMAIL_REDIRECT_URI` | — | `http://localhost:8000/api/gmail/callback` (dev) |
| `GMAIL_STATE_SECRET` | — | Any random string. HMAC key for OAuth CSRF protection |
| `FRONTEND_URL` | — | `http://localhost:3000` (dev). Used in OAuth redirect |

**Setup:** Google Cloud Console → APIs & Services → Credentials → OAuth 2.0 Client ID (Web). Enable Gmail API. Add `http://localhost:8000/api/gmail/callback` to authorized redirect URIs. Add test users in OAuth consent screen while in testing mode.

**Scopes requested:** `gmail.readonly`, `gmail.send`

### Phase 7 — Billing

| Key | Service | Purpose |
|-----|---------|---------|
| `STRIPE_SECRET_KEY` | Stripe | Create checkout sessions |
| `STRIPE_WEBHOOK_SECRET` | Stripe | Validate webhook signature (`whsec_...`) |

**Dev setup:** `stripe listen --forward-to localhost:8000/api/billing/webhook` — the CLI issues a temporary `STRIPE_WEBHOOK_SECRET`.

---

## Frontend (`frontend/.env.local`)

| Key | Value | Purpose |
|-----|-------|---------|
| `NEXT_PUBLIC_BACKEND_URL` | `http://localhost:8000` | Base URL for all API calls |
| `NEXT_PUBLIC_SUPABASE_URL` | `https://xxx.supabase.co` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `eyJ...` | Supabase anon key (safe to expose) |
| `NEXT_PUBLIC_STRIPE_PRO_PRICE_ID` | `price_...` | Stripe Pro plan price ID |

See `frontend/.env.local.example` for a template.

---

## Migration

Run once to set up Supabase schema:

```bash
cd backend
pip install psycopg2-binary   # if not installed
$env:DATABASE_URL="postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres"
python run_migration.py
```

Runs all `.sql` files in `supabase/migrations/` in order. Safe to re-run (uses `IF NOT EXISTS`).
