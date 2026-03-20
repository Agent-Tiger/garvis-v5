# Garvis — Architecture

## Voice Pipeline (per request)

```
Browser                                     Backend (FastAPI, port 8000)
───────                                     ────────────────────────────

1. User clicks mic → MediaRecorder starts
   AnalyserNode → WaveformVisualizer (canvas)

2. User clicks mic again → recorder.stop()
   Blob collected (audio/webm)

3. POST /api/voice ────────────────────────→
   FormData:
     audio      = webm blob
     history    = last 10 turns (Gemini format)
     user_id    = UUID from localStorage (persistent, no auth)
     session_id = UUID per browser session

                                            4. Deepgram REST
                                               POST listen?model=nova-2
                                               → transcript string

                                            5. CONCURRENTLY (both 1.5s timeout):
                                               ├─ Gemini intent classifier
                                               │  → web_search / financial_data /
                                               │     document_qa / memory_operation /
                                               │     general_conversation
                                               └─ Supabase pgvector recall
                                                  → "Things I know about you: ..."

                                            6. Tool dispatch (based on intent):
                                               web_search   → Tavily + Exa parallel
                                               financial    → Polygon.io REST
                                               document_qa  → Qdrant vector search
                                               general      → skip (no retrieval)

                                            7. Gemini 2.5 Flash
                                               system_prompt + memories + context
                                               + conversation history + transcript
                                               → response text (max 200 tokens)

                                            8. Cartesia TTS
                                               POST tts/bytes, sonic-english voice
                                               raw PCM → wrapped in WAV header
                                               → base64 encoded

                                            9. Background tasks (fire-and-forget):
                                               ├─ Redis: save turn (24h TTL)
                                               └─ Gemini: extract facts → Supabase pgvector

   ←─────────────────────────────────────── 10. JSON response:
                                                { transcript, response, audio, citations, intent }

11. Display transcript in panel
12. new Audio(objectURL).play() → hear Garvis
13. If citations → Sources button appears → SourceDrawer slide-out
```

## Why HTTP POST (not WebSocket)

WebSocket streaming was the original plan but failed on Windows due to:
- `websockets` v15 API breaking change (`ClientConnection` has no `.closed` attribute)
- Deepgram streaming + Finalize timing issues
- 3 concurrent async tasks with silent error swallowing
- AudioWorklet cross-origin constraints on Windows

HTTP POST is ~3s round-trip (vs 1.5s target) but it reliably works. Same approach used by the reference implementation.

## Frontend State Machine

```
idle → (click mic) → listening → (click mic) → thinking → speaking → idle
                                               (Deepgram+Gemini+Cartesia)
```

Interrupt: clicking mic while speaking calls `audio.pause()` → back to idle.

## User Identity

No auth yet. Each browser gets a persistent UUID stored in `localStorage` under `garvis_user_id`. This UUID is the `user_id` sent with every voice request and used to namespace:
- Qdrant document collections
- Supabase memory rows
- Redis session keys

## Conversation History

Stored in React state (`historyRef` in `useVoiceSession.ts`). Last 10 turns sent with each POST in Gemini format:
```json
[
  { "role": "user",  "parts": [{ "text": "..." }] },
  { "role": "model", "parts": [{ "text": "..." }] }
]
```
Lost on page refresh (in-memory only). Redis short-term memory is the persistence layer for session history when keys are configured.

## Document Upload Flow

```
POST /api/documents/upload (multipart, file + user_id)
  → parser.py: Unstructured.io extracts text
  → chunker.py: 800-char chunks, 200-char overlap
  → embedder.py: OpenAI text-embedding-3-small → 1536-dim vectors
  → store.py: Qdrant upsert, namespaced by user_id + doc_id
```

When user asks about a document, intent classifier fires `document_qa`, Qdrant returns top-5 chunks, injected into Gemini prompt.

## Billing

- Free plan: 20 min/day, web search only
- Pro plan ($15/mo): 300 min/month, 50 doc uploads, memory, financial data
- Stripe checkout: `POST /api/billing/checkout` → redirect URL
- Webhook: `POST /api/billing/webhook` handles `checkout.session.completed`, `customer.subscription.deleted`, `customer.subscription.paused`
- **Status:** Routes wired, Stripe webhook temporarily pointing to google.com for dev. Feature gating not yet implemented.

## Deployment (planned)

- Backend: Railway (`python:3.11-slim` Docker)
- Frontend: Vercel
- DB: Supabase (Postgres + pgvector)
- Vector: Qdrant Cloud
- Cache: Upstash Redis
