# Garvis

Voice-first conversational AI learning companion. User speaks, Garvis responds with voice — like a brilliant, knowledgeable friend.

## Hard Constraints

- Python 3.11 exactly (not 3.12+)
- OS: Windows
- No Pipecat — removed due to Windows incompatibility (numba/silero)
- No WebSocket voice pipeline — replaced with simple HTTP POST

## Architecture

See `docs/architecture.md` for the full breakdown.

**Short version:**

```
Browser mic → MediaRecorder (webm) → POST /api/voice/stream (SSE) → transcript → text → WAV → done
Backend: Deepgram REST → [intent + memory in parallel] → tool dispatch → Gemini → Cartesia → WAV
```

## Docs Index

| File | Contents |
|------|----------|
| `docs/architecture.md` | Full pipeline diagrams, auth, latency, billing overview |
| `docs/backend.md` | Routes, services, tools, memory modules |
| `docs/frontend.md` | Pages, components, hooks, types |
| `docs/database.md` | Supabase schema, Qdrant, Redis, auth setup |
| `docs/api-keys.md` | All API keys, which phase they unlock, status |
| `docs/what-works-now.md` | Current working state + known issues |

## Run Commands (Windows)

```bash
# Backend (first time setup)
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Backend (daily)
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload-dir app
# .venv/Scripts/python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000


# Frontend
cd frontend
npm install   # first time only
npm run dev
```

## Key Files

- `backend/app/api/routes/voice.py` — entire voice pipeline (STT → LLM → TTS, SSE streaming)
- `backend/app/pipeline/prompts/system_prompt.py` — Garvis personality prompt
- `backend/app/config/settings.py` — all env vars (Pydantic BaseSettings, loads from `.env`)
- `backend/app/services/usage.py` — feature gating (quota check + increment)
- `frontend/src/hooks/useVoiceSession.ts` — all voice + SSE logic on the frontend
- `frontend/src/hooks/useAuth.ts` — Supabase auth (Google OAuth + email)
- `frontend/src/components/voice/VoiceInterface.tsx` — main UI component

## API Keys Status

See `docs/api-keys.md`. All keys set except `POLYGON_API_KEY` (financial data — not needed now).

## Garvis Personality (use exactly)

Plain conversational English only. No markdown. No bullet points. No headers. Under 80 words by default unless asked to go deeper. Never open with filler phrases. One concrete analogy before going abstract. Acknowledge conversational cues naturally ("right", "exactly", "yeah"). Recognize "wait", "huh", "explain that again" as conversational turns, not commands. Synthesize sources naturally — never say "according to source 1". End conversationally.
