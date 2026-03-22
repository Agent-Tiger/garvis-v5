# Garvis — Backend Reference

FastAPI app. Entry point: `app/main.py`. Python 3.11 required.

## Run

```bash
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload-dir app
```

---

## Routers

| File | Prefix | Purpose |
|------|--------|---------|
| `app/api/routes/voice.py` | `/api/voice`, `/api/session` | Voice pipeline (main) + session history |
| `app/api/routes/documents.py` | `/api/documents` | Document upload + list + RAG |
| `app/api/routes/billing.py` | `/api/billing` | Stripe checkout + webhook + usage |
| `app/api/routes/gmail.py` | `/api/gmail` | Gmail OAuth flow (uses OAuthTokenManager) |
| `app/api/routes/calendar.py` | `/api/calendar` | Google Calendar OAuth flow |
| `app/api/routes/notion.py` | `/api/notion` | Notion OAuth flow |
| `app/api/routes/slack.py` | `/api/slack` | Slack OAuth flow |
| `app/api/routes/health.py` | `/health` | Health check |

All OAuth routes follow the same pattern: `GET /auth`, `GET /callback`, `GET /status`, `DELETE /disconnect`. See `docs/api-reference.md` for full endpoint shapes.

---

## Voice Routes (`voice.py`)

### `POST /api/voice/stream` (preferred)

SSE streaming endpoint. Returns events incrementally.

**Input (FormData):**
- `audio` — webm blob from MediaRecorder
- `history` — JSON array of last 10 Gemini turns
- `user_id` — UUID (from Supabase auth or localStorage)
- `session_id` — UUID per browser session

**SSE Events (in order):**
```
data: {"type": "transcript", "text": "..."}
data: {"type": "response", "text": "...", "citations": [...], "intent": "..."}
data: {"type": "audio", "data": "<base64 WAV>"}
data: {"type": "done"}
data: {"type": "ignored"}   # empty audio
data: {"type": "error", "message": "quota_exceeded"}
```

**Pipeline:**
1. Read audio bytes → check quota (`check_voice_limit`)
2. Deepgram REST STT → yield `transcript`
3. Parallel: intent classification + pgvector memory recall (1.5s timeout each)
4. Tool dispatch based on intent
5. Gemini 2.5 Flash (system prompt + memories + tool context + history) → yield `response`
6. Cartesia TTS → PCM → WAV → base64 → yield `audio`
7. Background: `_background_save` (Redis + memory extraction)

### `POST /api/voice` (legacy)

Single JSON response (all-or-nothing). Same pipeline but no streaming.

**Response:** `{ transcript, response, audio, citations, intent }`

### Key Internals

```python
# Module-level httpx connection pool (saves ~100–300ms per request)
_http_client: httpx.AsyncClient | None = None
def get_http_client() -> httpx.AsyncClient: ...

# Strip markdown for TTS (Cartesia reads asterisks aloud)
_MARKDOWN_RE = re.compile(r"(\*{1,2}|_{1,2}|~~|`+)|^#{1,6}\s+|...", re.MULTILINE)

# Cartesia config
_CARTESIA_VOICE_ID = "a0e99841-438c-4a64-b679-ae501e7d6091"
_SAMPLE_RATE = 22050  # Hz, 16-bit mono PCM
```

---

## Document Routes (`documents.py`)

### `POST /api/documents/upload`

**Input (multipart):** `file` (PDF/TXT/DOCX) + `x-user-id` header

**Pipeline:**
1. `check_doc_limit` — 429 if over quota
2. `parse_document` — Unstructured.io or UTF-8 decode
3. `chunk_text` — 800-char semantic chunks, 200-char overlap
4. `embed_text` (concurrent) — OpenAI text-embedding-3-small
5. `store_document` — Qdrant upsert, namespaced by user_id
6. Background: `increment_doc_count` in Supabase

**Response:** `{ doc_id, chunks, filename }`

---

## Billing Routes (`billing.py`)

| Endpoint | Purpose |
|----------|---------|
| `POST /api/billing/checkout` | Create Stripe checkout session → redirect URL |
| `GET /api/billing/plans` | List Free/Pro plan details |
| `GET /api/billing/usage` | User's current usage stats (reads `user_plans`) |
| `POST /api/billing/webhook` | Stripe webhook handler |

**Webhook events handled:**
- `checkout.session.completed` → `upgrade_user_to_pro()`
- `customer.subscription.deleted` → `downgrade_user_to_free()`
- `customer.subscription.paused` → `downgrade_user_to_free()`

**Usage response format:**
```json
{
  "plan": "free",
  "voice_seconds_used": 450,
  "voice_seconds_limit": 1200,
  "doc_count": 1,
  "doc_limit": 3,
  "reset_at": "2026-03-21T00:00:00Z"
}
```

---

## Services

### `app/services/usage.py`

All functions are async and fail-open (return permissive defaults if Supabase is not configured).

| Function | Purpose |
|----------|---------|
| `create_free_plan(user_id, ...)` | Upsert free plan row on first request |
| `check_voice_limit(user_id, ...)` | Returns `(allowed: bool, reason: str)` |
| `increment_voice_usage(user_id, seconds, ...)` | Atomic increment via SQL RPC |
| `check_doc_limit(user_id, ...)` | Returns `(allowed: bool, reason: str)` |
| `increment_doc_count(user_id, ...)` | Increment doc_count |
| `upgrade_user_to_pro(user_id, ...)` | Set pro limits + stripe IDs |
| `downgrade_user_to_free(user_id, ...)` | Reset to free limits |

**Plans:**
- Free: `voice_seconds_limit=1200` (20 min/day), `doc_limit=3`
- Pro: `voice_seconds_limit=18000` (300 min/month), `doc_limit=50`

### `app/services/supabase.py`

Singleton lazy-init async client. Returns `None` if `SUPABASE_URL` / `SUPABASE_KEY` not set.

### `app/services/stripe.py`

Lazy-init Stripe module. `create_checkout_session()`, `construct_webhook_event()`.

---

## Tools

### Intent Classifier (`app/tools/intent_classifier.py`)

`classify_intent(transcript, gemini_api_key)` → `{ intent, entities, rephrased_queries }`

Intents: `web_search`, `financial_data`, `document_qa`, `memory_operation`, `gmail_search`, `gmail_send`, `general_conversation`

Always returns `general_conversation` on error.

### Tool Registry (`app/tools/registry.py`)

`dispatch(intent, entities, queries, user_id, settings)` → `ContextPayload`

Routes intent to the appropriate tool module. Returns empty payload for `general_conversation`.

> Gmail routing: builds query from `entities` only (never `rephrased_queries`). Empty entities → `in:inbox`. See `lessons-learned.md`.

### Web Search (`app/tools/web_search.py`)

`web_search(queries, tavily_key, exa_key)` → `ContextPayload`

Runs Tavily + Exa in parallel via `asyncio.to_thread`. Deduplicates by URL, ranks by score. Returns top 5 results + formatted context string.

### Financial Data (`app/tools/financial.py`)

`financial_data(entities, polygon_key)` → `ContextPayload`

Detects ticker symbols (1–5 uppercase letters), fetches Polygon.io snapshots. FRED macroeconomic data if needed.

### Document QA (`app/tools/document_qa.py`)

`document_qa(query, user_id, openai_key, qdrant_url, qdrant_key)` → `ContextPayload`

Embeds query, searches Qdrant (user_id filtered), returns top 5 chunk snippets + citations.

### Gmail (`app/tools/gmail.py`)

`gmail_search(query, user_id, client_id, client_secret, supabase_url, supabase_key)` → `ContextPayload`

- Fetches valid token from `user_oauth_tokens`, auto-refreshes if within 60s of expiry
- Gmail search with `format=full`, decodes body: `text/plain` → `text/html` (strip tags) → snippet fallback
- Returns `[Gmail not connected]` content if no token found

`gmail_send(draft_context, ...)` → `ContextPayload` — returns draft for Garvis to read back; does not send

`gmail_confirm_send(to, subject, body, ...)` → `ContextPayload` — actually sends via Gmail REST API

**Gmail routes (`app/api/routes/gmail.py`):**

| Endpoint | Purpose |
|----------|---------|
| `GET /api/gmail/auth` | Returns Google OAuth consent URL (HMAC-signed state) |
| `GET /api/gmail/callback` | Exchanges code → stores tokens in Supabase |
| `GET /api/gmail/status` | Returns `{ connected: bool }` |
| `DELETE /api/gmail/disconnect` | Revokes token + deletes from Supabase |

### Normalizer (`app/tools/normalizer.py`)

```python
@dataclass Citation(url, title, snippet)
@dataclass ContextPayload(intent, content, citations)
```

Unified output format for all tools.

---

## Memory

### Short-Term (`app/memory/short_term.py`)

`SessionMemory(session_id, redis_url, redis_token)`

- `save_turn(user_text, assistant_text)` — LPUSH to Redis, 24h TTL
- `get_turns(limit=20)` — last N turns
- Key format: `session:{session_id}:turns`

### Long-Term (`app/memory/long_term.py`)

`LongTermMemory(user_id, supabase_url, supabase_key, openai_key)`

- `store_memory(text, metadata)` — embed (OpenAI) + upsert to `user_memories`
- `recall(query, limit=5)` — pgvector cosine similarity via `match_user_memories` RPC
- `get_context_string(query)` — formatted string for prompt injection

### Memory Extractor (`app/memory/extractor.py`)

`extract_memories(history, gemini_key)` → `list[str]`

Uses Gemini 2.5 Flash with JSON mode to extract 3–5 memorable facts from conversation history. Fires when history has ≥ 4 turns.

---

## Documents (RAG)

| Module | Function | Purpose |
|--------|----------|---------|
| `app/documents/parser.py` | `parse_document(bytes, filename)` | Extract text (Unstructured or UTF-8) |
| `app/documents/chunker.py` | `chunk_text(text, size=800, overlap=200)` | Semantic chunking with paragraph/sentence fallback |
| `app/documents/embedder.py` | `embed_text(text, api_key)` | OpenAI text-embedding-3-small (1536-dim) |
| `app/documents/store.py` | `store_document(user_id, doc_id, ...)` | Qdrant upsert, collection `garvis_documents` |

---

## System Prompt (`app/pipeline/prompts/system_prompt.py`)

`build_system_prompt()` → injects current date.

Key rules: no markdown, no lists, 1–3 sentences by default, hard-banned filler phrases ("Great question", "Certainly", etc.), contractions required, emotional acknowledgment before advice, no trailing questions, synthesize sources without attribution.

---

## Config (`app/config/settings.py`)

Pydantic `BaseSettings` loading from `backend/.env`. All keys optional except `DEEPGRAM_API_KEY`, `GEMINI_API_KEY`, `CARTESIA_API_KEY` for basic voice.

See `docs/api-keys.md` for full key list.
