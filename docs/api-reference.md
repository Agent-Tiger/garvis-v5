# API Reference

All routes are on `http://localhost:8000`. Header `x-user-id: <localStorage UUID>` required on all non-public routes.

## Voice

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/voice/stream` | `x-user-id` | SSE streaming voice pipeline (preferred) |
| POST | `/api/voice` | `x-user-id` | Non-streaming (returns JSON, no function calling) |
| GET | `/api/session/history` | `x-user-id` | Returns last N session turns from Redis |

### POST /api/voice/stream
- **Body**: `multipart/form-data` — `audio` (webm blob), `history` (JSON string), `user_id`, `session_id`, `tts_provider` ("cartesia" | "elevenlabs")
- **Response**: SSE stream of events:
  - `{"type": "transcript", "text": "..."}`
  - `{"type": "response", "text": "...", "citations": [...], "intent": "...", "function_turns": [...]}`
  - `{"type": "audio_chunk", "data": "<base64 PCM>"}` (streamed)
  - `{"type": "audio_done"}`
  - `{"type": "done"}`
  - `{"type": "ignored"}` — silence detected, no transcript
  - `{"type": "error", "message": "..."}`

### GET /api/session/history
- **Query**: `session_id`, `limit` (default 20)
- **Response**: `{"turns": [{"user": "...", "assistant": "..."}, ...]}`

## Documents

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/documents/upload` | `x-user-id` | Upload, parse, chunk, embed, store in Qdrant |
| GET | `/api/documents/list` | `x-user-id` | List all documents for user (deduped by doc_id) |

### POST /api/documents/upload
- **Body**: `multipart/form-data` — `file` (PDF/TXT/DOCX)
- **Response**: `{"doc_id": "...", "filename": "...", "chunks": N}`

### GET /api/documents/list
- **Response**: `{"documents": [{"doc_id": "...", "filename": "...", "chunks": N}]}`

## Billing

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/billing/checkout` | none | Create Stripe Checkout Session |
| GET | `/api/billing/plans` | none | List available plans |
| GET | `/api/billing/usage` | `x-user-id` | Get user quota and usage |
| POST | `/api/billing/webhook` | Stripe sig | Handle Stripe events |

### GET /api/billing/usage
- **Response**: `{"plan": "free"|"pro", "voice_seconds_used": N, "voice_seconds_limit": N, "doc_count": N, "doc_limit": N, "reset_at": "ISO"}`

## OAuth (Gmail, Calendar, Notion, Slack)

Same pattern for all 4 providers. Replace `{provider}` with `gmail`, `calendar`, `notion`, `slack`.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/{provider}/auth` | `x-user-id` | Returns `{"auth_url": "..."}` for OAuth consent |
| GET | `/api/{provider}/callback` | — | OAuth redirect handler (called by provider, not frontend) |
| GET | `/api/{provider}/status` | `x-user-id` | Returns `{"connected": bool}` |
| DELETE | `/api/{provider}/disconnect` | `x-user-id` | Revoke + delete stored tokens |

### OAuth Connect Flow
1. Frontend calls `GET /api/{provider}/auth` with `x-user-id` header
2. Backend returns `{"auth_url": "https://accounts.google.com/..."}`
3. Frontend does `window.location.href = auth_url`
4. User grants consent, provider redirects to `/api/{provider}/callback?code=...&state=...`
5. Backend exchanges code, stores tokens in `user_oauth_tokens` Supabase table
6. Backend redirects to `{FRONTEND_URL}/settings?{provider}=connected`

## Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |
