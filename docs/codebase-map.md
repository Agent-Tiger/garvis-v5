# Codebase Map

## Request Flow (voice, the happy path)

```
Browser mic → MediaRecorder → POST /api/voice/stream (SSE)
  backend/app/api/routes/voice.py → voice_stream()
    1. Deepgram REST STT  → transcript text
    2. asyncio.gather:
       a. classify_intent(transcript) → intent, entities, queries, gmail_filters
       b. LongTermMemory.get_context_string(transcript) → memory string
    3. tool_registry.dispatch(intent, entities, queries, user_id, ...) → ContextPayload
    4. build_system_prompt() + inject memory + inject tool context → Gemini system
    5. Gemini 2.5 Flash → response text (+ function calling for Gmail/Calendar/Notion)
    6. Cartesia or ElevenLabs TTS → PCM chunks → SSE audio_chunk events
    7. asyncio.create_task(_background_save(...)) → Redis + LongTermMemory
→ SSE events: transcript | response | audio_chunk | audio_done | done | error | ignored
```

## Module Map

### Backend (`backend/app/`)

| Module | File | Purpose |
|---|---|---|
| Voice pipeline | `api/routes/voice.py` | STT→intent→tools→LLM→TTS, SSE streaming, session history |
| Intent classifier | `tools/intent_classifier.py` | Gemini call → JSON with intent, entities, queries |
| Tool registry | `tools/registry.py` | Routes intent → correct tool module |
| Gmail tool | `tools/gmail.py` + `tools/gmail_function.py` | Search/send/confirm via Gmail API + Gemini function calling |
| Calendar tool | `tools/calendar.py` + `tools/calendar_function.py` | List/create events via Google Calendar API |
| Notion tool | `tools/notion.py` + `tools/notion_function.py` | Search pages/databases via Notion API |
| Slack tool | `tools/slack.py` | Search messages, post to channels |
| Financial tool | `tools/financial.py` | Polygon snapshot + fundamentals + 52w range + earnings |
| Web search | `tools/web_search.py` | Tavily (primary) + Exa (fallback) |
| Document QA | `tools/document_qa.py` | OpenAI embed query → Qdrant similarity search |
| Context shape | `tools/normalizer.py` | `ContextPayload(intent, content, citations)` dataclass |
| Short-term memory | `memory/short_term.py` | Redis list per session, 24h TTL |
| Long-term memory | `memory/long_term.py` | Supabase pgvector, 0.75 similarity threshold |
| Memory extractor | `memory/extractor.py` | Gemini extracts facts from conversation history |
| OAuth routes | `api/routes/gmail.py` + calendar + notion + slack | OAuth 2.0 flows (auth, callback, status, disconnect) |
| OAuth tokens | `services/oauth_token_manager.py` | Shared Supabase upsert/refresh/revoke for all providers |
| CSRF helpers | `services/oauth_helpers.py` | HMAC sign_state/verify_state shared by all OAuth routes |
| Usage/billing | `services/usage.py` | Quota check + increment, free/pro plan logic |
| Document upload | `api/routes/documents.py` + `documents/` | Parse → chunk → embed → Qdrant |
| Config | `config/settings.py` | All env vars (Pydantic BaseSettings) |
| Entry point | `main.py` | FastAPI app, CORS, router registration |

### Frontend (`frontend/src/`)

| Module | File | Purpose |
|---|---|---|
| Voice hook | `hooks/useVoiceSession.ts` | All voice state: recording, SSE parsing, audio scheduling, VAD |
| OAuth hook | `hooks/useOAuthProvider.ts` | Single hook for all 4 OAuth providers, parameterized |
| Auth hook | `hooks/useAuth.ts` | Supabase auth (Google OAuth + email) |
| VAD | `lib/voice/vad.ts` | Voice activity detection state machine |
| Audio analysis | `lib/voice/audioAnalysis.ts` | Multi-layer audio validation before submission |
| VAD config | `lib/voice/config.ts` | Tuning params (thresholds, durations, FFT) |
| PCM utils | `lib/audio/pcm.ts` | Float32↔Int16 conversion |
| Shared utils | `lib/utils.ts` | `BACKEND_URL` + `getUserId()` — import from here, nowhere else |
| Voice UI | `components/voice/VoiceInterface.tsx` | Main chat UI: transcript + control bar |
| Transcript | `components/TranscriptPanel.tsx` | Renders conversation entries |
| Source drawer | `components/SourceDrawer.tsx` | Side panel for web citations |
| Doc upload | `components/DocumentUpload.tsx` | Drag-drop upload + persistent doc list |
| Settings page | `app/(app)/settings/page.tsx` | Account, plan, OAuth integrations |
| Landing page | `app/page.tsx` + `components/landing/` | Marketing page |

## Key Identities

- **user_id**: localStorage UUID from `getUserId()` in `lib/utils.ts`. Used everywhere for backend data. Never use Supabase `user.id`.
- **session_id**: localStorage UUID stored as `garvis_session_id`. Scopes Redis short-term memory.
- **SUPABASE_KEY**: Must be `service_role` key on backend, `anon` key on frontend.
