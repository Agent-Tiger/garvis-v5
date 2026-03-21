# Garvis — Current State

Last updated: 2026-03-20

---

## Working ✅

### Voice Pipeline
- Click mic → speak → click again → Garvis responds with voice
- SSE streaming: transcript visible at ~700ms, text at ~2s, audio at ~3s
- Waveform visualizer during recording and playback
- Interrupt: click mic while Garvis is speaking → stops immediately
- Conversation history maintained in-memory per session

### Intent Classification
Every voice request routes to one of:
- `web_search` → Tavily + Exa in parallel → top 5 results injected into prompt
- `financial_data` → Polygon.io (no key set — falls back to Gemini knowledge)
- `document_qa` → Qdrant vector search over uploaded docs
- `general_conversation` → pure Gemini, no retrieval

### Web Search
- Tavily + Exa run in parallel, results deduplicated and ranked
- Citations returned → Sources button appears → SourceDrawer slide-out

### Auth (Google OAuth + Email)
- Login page: Google OAuth button + email/password form
- Callback: `/auth/callback` → exchanges token → redirects to `/chat`
- Sign-out button in nav
- Root `/` redirects: authenticated → `/chat`, unauthenticated → `/login`

### Feature Gating
- `user_plans` table tracks `voice_seconds_used`, `voice_seconds_limit`, `doc_count`, `doc_limit`
- Free plan created automatically on first voice request
- Quota checked before processing; returns `{ error: "quota_exceeded" }` if over limit
- Settings page shows live usage with progress bars

### Memory Architecture
- **Short-term:** Redis saves each turn (Upstash, 24h TTL)
- **Long-term:** Supabase pgvector — facts extracted by Gemini and stored as 1536-dim embeddings
- Recalled semantically at start of each turn, injected into system prompt

### Supabase Schema
- `user_memories`, `user_plans`, `sessions` tables created
- `match_user_memories` RPC function for pgvector cosine search
- `increment_voice_seconds` atomic RPC
- Migrations applied: 001, 002, 003

### Document Upload UI
- Drag-and-drop at `/documents`
- Shows upload progress states (uploading → processing → done)
- Doc list with chunk count and upload date

### Settings + Billing UI
- Live usage stats (voice minutes, doc count) with progress bars
- Upgrade to Pro button (Stripe checkout wired, webhook placeholder)

---

## Not Working / Incomplete ⚠️

### Financial Data
- `POLYGON_API_KEY` not set → financial intent answers from Gemini training data only (no live prices)

### Document RAG
- Requires `OPENAI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY` — confirm these are set in `backend/.env`

### Conversation History on Refresh
- `historyRef` lives in React state — lost on page refresh
- Redis has the turns but frontend doesn't reload them on mount
- Fix: on mount, call `GET /api/session/history` and seed `historyRef`

### Document List Persistence
- Documents page only shows docs uploaded in the current session
- Fix: on mount, call Qdrant to list docs for user_id

### Stripe Webhook
- Webhook URL currently a placeholder — not receiving events
- For local dev: `stripe listen --forward-to localhost:8000/api/billing/webhook`

### Deployment
- Not deployed yet — running locally only
- Railway config (`railway.toml`) and Vercel config (`vercel.json`) exist but untested

---

## Known Issues / Gotchas

- **Port 8000 stuck:** `Get-Process python* | Stop-Process -Force` in PowerShell, then restart uvicorn
- **Frontend hot reload:** Next.js auto-reloads; backend uses `--reload-dir app` to avoid watching `.venv`
- **user_id for guests:** Generated from `localStorage.getItem('garvis_user_id')`. Clearing browser storage resets identity and loses all memories
- **Migration:** Run only once per environment. Safe to re-run (IF NOT EXISTS guards).
- **Python version:** Must be 3.11 exactly. `py -3.11` on Windows.
