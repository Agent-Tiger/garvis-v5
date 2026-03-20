# Garvis — API Keys Reference

All keys live in `backend/.env`. The backend loads them via Pydantic BaseSettings (`app/config/settings.py`). Missing optional keys are silently ignored — features degrade gracefully.

## Required (Phase 1 — voice works)

| Key | Service | Used for |
|-----|---------|---------|
| `DEEPGRAM_API_KEY` | Deepgram | STT — POST to `api.deepgram.com/v1/listen`, model nova-2 |
| `GEMINI_API_KEY` | Google AI | LLM responses + intent classification + memory extraction |
| `CARTESIA_API_KEY` | Cartesia | TTS — `api.cartesia.ai/tts/bytes`, voice `a0e99841-...`, model sonic-english |

## Phase 2 — Web Search

| Key | Service | Used for |
|-----|---------|---------|
| `TAVILY_API_KEY` | Tavily | Primary web search (sync client, run via `asyncio.to_thread`) |
| `EXA_API_KEY` | Exa | Secondary web search, runs in parallel with Tavily |

If only one key is set, only that provider runs. If neither is set, `web_search` intent degrades to `general_conversation`.

## Phase 3 — Document RAG

| Key | Service | Used for |
|-----|---------|---------|
| `OPENAI_API_KEY` | OpenAI | Embeddings (`text-embedding-3-small`, 1536-dim) for both doc upload and memory recall |
| `QDRANT_URL` | Qdrant Cloud | Vector DB — stores document chunks, namespaced by user_id |
| `QDRANT_API_KEY` | Qdrant Cloud | Auth for Qdrant Cloud (not needed for local Qdrant) |

Required together — all three must be set for document upload and `document_qa` intent to work.

## Phase 4 — Memory

| Key | Service | Used for |
|-----|---------|---------|
| `SUPABASE_URL` | Supabase | Long-term memory (pgvector table `user_memories`) |
| `SUPABASE_KEY` | Supabase | Anon/service key for Supabase client |
| `UPSTASH_REDIS_URL` | Upstash Redis | Short-term session memory (24h TTL) |
| `UPSTASH_REDIS_TOKEN` | Upstash Redis | Auth token for Upstash |

Supabase memory requires `OPENAI_API_KEY` too (for embedding queries before recall).
Redis is independent — session turns saved even without Supabase.

**Supabase setup needed:** Run `backend/supabase/migrations/001_initial.sql` in the Supabase SQL editor to create the `user_memories` table and `match_user_memories` RPC function.

## Phase 5 — Financial Data

| Key | Service | Used for |
|-----|---------|---------|
| `POLYGON_API_KEY` | Polygon.io | Real-time stock prices, triggered by `financial_data` intent |

**Status: NOT YET SET.** Without this key, financial queries fall through to general Gemini knowledge (no live prices).

## Phase 6 — Billing

| Key | Service | Used for |
|-----|---------|---------|
| `STRIPE_SECRET_KEY` | Stripe | Create checkout sessions, verify webhooks |
| `STRIPE_WEBHOOK_SECRET` | Stripe | Validate webhook signature (starts with `whsec_`) |

**Webhook events to listen for:** `checkout.session.completed`, `customer.subscription.deleted`, `customer.subscription.paused`

**Dev setup:** Use `stripe listen --forward-to localhost:8000/api/billing/webhook` instead of a real URL. The CLI gives you a temporary `STRIPE_WEBHOOK_SECRET`.

**Current status:** Webhook URL temporarily set to google.com (placeholder). Feature gating (free vs pro limits) not yet implemented.

## Frontend Keys

Lives in `frontend/.env.local`:

| Key | Value | Used for |
|-----|-------|---------|
| `NEXT_PUBLIC_BACKEND_URL` | `http://localhost:8000` | Base URL for all API calls from the browser |
| `NEXT_PUBLIC_BACKEND_WS_URL` | `ws://localhost:8000` | Legacy, not used (kept for reference) |
