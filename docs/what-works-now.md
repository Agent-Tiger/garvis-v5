# Garvis — Current State

Last updated: 2026-03-19

## What Works Right Now

### Voice (Phase 1) ✅
- Click mic → speak → click again → Garvis responds with voice
- ~3s round-trip latency (Deepgram + Gemini + Cartesia all sequential)
- Conversation history maintained per browser session (in-memory, lost on refresh)
- Waveform visualizer during recording
- Interrupt: click mic while Garvis is speaking → stops audio

### Intent Classification ✅ (wired, active)
Every voice request runs intent classification against:
- `web_search` — triggers Tavily + Exa
- `financial_data` — triggers Polygon.io
- `document_qa` — triggers Qdrant vector search
- `memory_operation` — uses recalled memories, no external search
- `general_conversation` — pure Gemini, no retrieval

### Web Search ✅ (active, Tavily key set)
- Triggered automatically when intent = `web_search`
- Tavily + Exa run in parallel
- Top 5 results injected into Gemini prompt
- Citations returned to frontend → Sources button appears → SourceDrawer

### Memory Architecture ✅ (wired)
- Short-term: Redis saves each turn (Upstash keys set)
- Long-term: Supabase pgvector stores extracted facts (Supabase keys set)
- Background task after each turn: extract facts → store
- Recalled at start of each turn: semantic search over stored facts

### Document Upload UI ✅ (frontend built)
- Drag-and-drop at `/documents`
- Sends to `POST /api/documents/upload`

### Settings + Billing UI ✅ (frontend built)
- Plan comparison at `/settings`
- Stripe checkout wired (webhook URL = google.com placeholder for now)

## What's NOT Yet Working

### Financial Data ⚠️ (no key)
- `POLYGON_API_KEY` not set
- Financial intent will classify correctly but return empty context
- Garvis will answer from general Gemini knowledge (no live prices)

### Document RAG ⚠️ (needs setup)
- `OPENAI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY` not confirmed set
- Document upload will fail silently without these
- Need to create Qdrant collection

### Supabase Memory Schema ⚠️ (needs migration)
- `user_memories` table and `match_user_memories` RPC need to be created
- Run `backend/supabase/migrations/001_initial.sql` in Supabase SQL editor

### Auth ❌ (not started)
- Login page shows "Auth coming soon"
- Currently using anonymous localStorage UUID as user_id
- No route protection

### Feature Gating ❌ (not started)
- Free vs Pro limits not enforced
- Stripe webhook handler logs events but doesn't update user plan in DB

### Deployment ❌ (not started)
- No Railway config
- No Vercel config
- Running locally only

## Known Issues / Gotchas

- **Multiple Python processes:** If something breaks on port 8000, use PowerShell `Get-Process python* | Stop-Process -Force` then restart uvicorn
- **Frontend hot reload:** Next.js auto-reloads on file change. Backend uses `--reload-dir app` to avoid watching `.venv`
- **Stripe webhook:** Currently pointing to google.com. For local testing use `stripe listen --forward-to localhost:8000/api/billing/webhook`
- **user_id:** Generated from `localStorage.getItem('garvis_user_id')`. Clearing browser storage resets user identity and loses all memories
