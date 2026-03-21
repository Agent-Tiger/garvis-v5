# Garvis — Architecture

## Overview

Voice-first AI learning companion. User speaks → Garvis responds with voice. HTTP POST + SSE streaming (not WebSocket — Windows incompatibility).

**Stack:** Deepgram (STT) → Gemini 2.5 Flash (LLM) → Cartesia (TTS) | FastAPI backend, Next.js frontend, Supabase (auth + DB + OAuth tokens), Qdrant (vectors), Upstash Redis (session cache).

---

## Voice Pipeline (per request)

```
Browser                                     Backend (FastAPI :8000)
───────                                     ──────────────────────

1. User clicks mic → MediaRecorder starts
   AnalyserNode feeds WaveformVisualizer

2. User clicks mic again → recorder.stop()
   webm Blob collected

3. POST /api/voice/stream ─────────────────→
   FormData: audio, history (last 10 turns),
             user_id, session_id

                                            4. Deepgram REST (nova-2)
                                               → transcript string

                                            ── SSE event 1: "transcript" ──→

                                            5. CONCURRENTLY (1.5s timeout each):
                                               ├─ Gemini intent classifier
                                               │  → web_search / financial_data /
                                               │     document_qa / general_conversation
                                               └─ Supabase pgvector recall
                                                  → "Things I know about you: ..."

                                            6. Tool dispatch (intent-based):
                                               web_search   → Tavily + Exa (parallel)
                                               financial    → Polygon.io REST
                                               document_qa  → Qdrant vector search
                                               gmail_search → Gmail REST API (format=full)
                                               gmail_send   → draft read-back (confirm first)
                                               general      → skip

                                            7. Gemini 2.5 Flash
                                               system_prompt + memories + tool context
                                               + history + transcript → response text

                                            ── SSE event 2: "response" + citations ──→

                                            8. Cartesia TTS (sonic-english)
                                               PCM → WAV header → base64

                                            9. Background (fire-and-forget):
                                               ├─ Redis: save turn (24h TTL)
                                               └─ Gemini: extract facts → Supabase pgvector

                                            ── SSE event 3: "audio" (base64 WAV) ──→
                                            ── SSE event 4: "done" ──────────────→

4. Display transcript + response text
5. Decode base64 → Blob → Audio.play()
6. Citations → Sources button → SourceDrawer
```

---

## Frontend State Machine

```
idle → [click mic] → listening → [click mic] → thinking → speaking → idle
                                 (waiting for SSE)
```

Interrupt: clicking mic while speaking calls `audio.pause()` → resets to idle.

---

## Latency Profile

| Step | Time |
|------|------|
| Deepgram STT | ~700ms → transcript SSE fires |
| Intent + memory recall (parallel) | ~500ms |
| Tool dispatch | 0–800ms (skipped for general) |
| Gemini response | ~800ms → response SSE fires |
| Cartesia TTS | ~800ms → audio SSE fires |
| **Total to first audio** | **~2.5–3.5s** |

SSE streaming shows transcript at ~700ms and text at ~2s — perceived latency is lower than full round-trip.

---

## User Identity & Auth

- **Auth:** Supabase Auth (Google OAuth + email/password)
- **user_id:** Always the localStorage UUID from `getUserId()` in `useVoiceSession`. This is the canonical identity for all backend operations (Qdrant, Redis, Supabase memories, Gmail tokens, billing). Supabase `user.id` is only used for Supabase Auth itself.
- **Namespacing:** user_id scopes Qdrant documents, Supabase memories, Redis sessions, usage plans, OAuth tokens
- **Guest mode:** If not authenticated, localStorage UUID is auto-generated on first load and persists across sessions

> ⚠️ Critical: any new feature that stores data per-user must use the localStorage UUID, not Supabase `user.id`. See `lessons-learned.md`.

---

## Document Upload Flow

```
POST /api/documents/upload (multipart: file, x-user-id)
  1. Check doc quota (user_plans.doc_count vs doc_limit)
  2. Parse: Unstructured.io (PDF/DOCX) or UTF-8 decode (TXT)
  3. Chunk: 800-char semantic chunks, 200-char overlap
  4. Embed: OpenAI text-embedding-3-small (1536-dim), concurrent
  5. Store: Qdrant upsert, namespaced user_id + doc_id
  6. Increment: doc_count in Supabase user_plans (background)
Response: { doc_id, chunks, filename }
```

When user asks about a document → intent = `document_qa` → Qdrant top-5 chunks → injected into Gemini prompt.

---

## Memory Flow

```
Each turn → background tasks:
  ├─ Redis LPUSH session:{id}:turns  (short-term, 24h TTL)
  └─ When history ≥ 4 turns:
       Gemini extracts 3–5 facts → embed → Supabase pgvector upsert

Next turn → at start, concurrently with intent:
  Supabase pgvector cosine search → top 5 facts
  → injected into system prompt as "Things I know about you: ..."
```

---

## Billing & Feature Gating

- **Free:** 1200 sec/day voice (20 min), 3 doc uploads
- **Pro:** 18000 sec/month voice (300 min), 50 doc uploads
- **Enforcement:** `check_voice_limit()` / `check_doc_limit()` before processing; HTTP 429 if exceeded
- **Upgrade:** Stripe checkout → webhook `checkout.session.completed` → `upgrade_user_to_pro()`
- **Reset:** Daily (free) or monthly (pro) via `reset_at` timestamp in `user_plans`

---

## Deployment (planned)

| Service | Platform |
|---------|----------|
| Backend | Railway (`python:3.11-slim`) |
| Frontend | Vercel |
| Database | Supabase (Postgres + pgvector) |
| Vectors | Qdrant Cloud |
| Cache | Upstash Redis |

---

## Why HTTP POST + SSE (not WebSocket)

WebSocket failed on Windows due to `websockets` v15 API changes, Deepgram streaming timing issues, AudioWorklet cross-origin constraints, and silent async task failures. HTTP POST is reliable; SSE gives incremental updates without the complexity.
