# Garvis — Current State

Last updated: 2026-03-21

---

## Working ✅

### Voice Pipeline
- Click mic → speak → click again → Garvis responds with voice
- SSE streaming: transcript visible at ~700ms, text at ~2s, audio at ~3s
- Waveform visualizer during recording and playback
- Interrupt: click mic while Garvis is speaking → stops immediately
- Conversation history maintained in-memory per session

### Hands-Free Mode
- Toggle button activates VAD (Voice Activity Detection)
- Web Audio API `AnalyserNode` + RMS energy calculation detects speech automatically
- 4-layer noise rejection: duration, absolute floor, impulsive noise, ambient-relative
- Self-trigger prevention: `canRecordRef` gate blocks recording during pipeline/TTS
- Barge-in: speaking while Garvis talks interrupts and starts recording
- VAD waveform visible during hands-free idle state

### Intent Classification
Every voice request routes to one of:
- `web_search` → Tavily + Exa in parallel → top 5 results injected into prompt
- `financial_data` → Polygon.io (no key set — falls back to Gemini knowledge)
- `document_qa` → Qdrant vector search over uploaded docs
- `gmail_search` → Gmail REST API → top 5 emails fetched with full body
- `gmail_send` → draft read-back flow (user confirms before send)
- `general_conversation` → pure Gemini, no retrieval

### Gmail Integration
- OAuth flow: Settings → Connect Gmail → Google consent → redirects back
- Tokens stored in Supabase `user_oauth_tokens` with auto-refresh
- Searches use entities as Gmail query terms; falls back to `in:inbox` for recency requests
- Full email body fetched and decoded (text/plain preferred, HTML stripped as fallback)
- Disconnect: revokes Google token + deletes from Supabase
- Settings page shows connected/not-connected state with connect/disconnect buttons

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
- `user_memories`, `user_plans`, `sessions`, `user_oauth_tokens` tables created
- `match_user_memories` RPC function for pgvector cosine search
- `increment_voice_seconds` atomic RPC
- Migrations applied: 001, 002, 003, 004

### Document Upload UI
- Drag-and-drop at `/documents`
- Shows upload progress states (uploading → processing → done)

### Settings + Billing UI
- Live usage stats (voice minutes, doc count) with progress bars
- Upgrade to Pro button (Stripe checkout wired, webhook placeholder)
- Gmail connection section with connected/not-connected state

---

## Not Working / Incomplete ⚠️

### Financial Data
- `POLYGON_API_KEY` not set → financial intent answers from Gemini training data only (no live prices)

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

### Gmail Send
- Draft read-back is implemented; actual send (`gmail_confirm_send`) is not yet wired to a confirmation intent
- Garvis can read the draft but can't yet send after "yes, send it"

### Deployment
- Not deployed yet — running locally only

---

## Known Issues / Gotchas

- **Port 8000 stuck:** `Get-Process python* | Stop-Process -Force` in PowerShell, then restart uvicorn
- **Frontend hot reload:** Next.js auto-reloads; backend uses `--reload-dir app` to avoid watching `.venv`
- **user_id identity:** Always localStorage UUID (`garvis_user_id`). Clearing browser storage resets all identity and loses all memories, Gmail connection, and docs. See `lessons-learned.md`.
- **SUPABASE_KEY must be service_role key** — anon key causes 401 RLS errors on server-side writes
- **Backend .env changes** require full uvicorn restart — `--reload-dir app` doesn't watch .env
- **Migration:** Run only once per environment. Safe to re-run (IF NOT EXISTS guards).
- **Python version:** Must be 3.11 exactly. `py -3.11` on Windows.
