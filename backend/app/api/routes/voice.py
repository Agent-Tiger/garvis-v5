"""Voice endpoint — garvis_v5.

Flow per request:
  1. Deepgram REST → transcript
  2. Concurrently: intent classification + long-term memory recall
  3. Tool dispatch (web search / financial / document QA) based on intent
  4. Build enriched system prompt (memory + retrieved context)
  5. Gemini 2.5 Flash → response text
  6. Cartesia TTS → WAV base64
  7. Background: save turn to Redis + extract long-term memories
"""

import asyncio
import base64
import io
import json
import logging
import re
import wave

import httpx
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import StreamingResponse
from google import genai
from google.genai import types as gtypes
import json as _json

from app.config.settings import settings
from app.memory.extractor import extract_memories
from app.memory.long_term import LongTermMemory
from app.memory.short_term import SessionMemory
from app.pipeline.prompts.system_prompt import build_system_prompt
from app.services.usage import check_voice_limit, increment_voice_usage, create_free_plan
from app.tools import registry as tool_registry
from app.tools.intent_classifier import classify_intent

logger = logging.getLogger(__name__)
router = APIRouter()

# Module-level client for connection pooling (reuses TCP connections)
_http_client: httpx.AsyncClient | None = None

def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=30.0)
    return _http_client

_CARTESIA_VOICE_ID = "a0e99841-438c-4a64-b679-ae501e7d6091"
_CARTESIA_VERSION  = "2024-06-10"
_SAMPLE_RATE       = 22050
_MARKDOWN_RE       = re.compile(
    r"(\*{1,2}|_{1,2}|~~|`+)|^#{1,6}\s+|^[-*+]\s+", re.MULTILINE
)


def _strip_md(text: str) -> str:
    return _MARKDOWN_RE.sub("", text).strip()


def _pcm_to_wav(pcm: bytes, sample_rate: int = _SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


# ── background task: save turn + extract memories ─────────────────────────────

async def _background_save(
    user_id: str,
    session_id: str,
    transcript: str,
    response_text: str,
    history: list,
) -> None:
    """Fire-and-forget: persist turn to Redis and extract long-term memories."""
    try:
        session = SessionMemory(
            session_id=session_id or user_id,
            redis_url=settings.UPSTASH_REDIS_URL,
            redis_token=settings.UPSTASH_REDIS_TOKEN,
        )
        await session.save_turn(transcript, response_text)
    except Exception as exc:
        logger.debug("_background_save: Redis error — %s", exc)

    # Extract long-term memories when history is long enough
    if len(history) >= 4:
        try:
            facts = await extract_memories(history, settings.GEMINI_API_KEY)
            if facts:
                ltm = LongTermMemory(
                    user_id=user_id,
                    openai_key=settings.OPENAI_API_KEY,
                    supabase_url=settings.SUPABASE_URL,
                    supabase_key=settings.SUPABASE_KEY,
                )
                for fact in facts:
                    await ltm.store_memory(fact)
                logger.info("Stored %d long-term memories for user %s", len(facts), user_id)
        except Exception as exc:
            logger.debug("_background_save: memory extraction error — %s", exc)


# ── main endpoint ──────────────────────────────────────────────────────────────

@router.post("/api/voice")
async def voice(
    audio: UploadFile = File(...),
    history: str = Form("[]"),
    user_id: str = Form("guest"),
    session_id: str = Form(""),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        return {"ignored": True}

    # Ensure user plan exists (create free plan on first use)
    asyncio.create_task(create_free_plan(user_id, settings.SUPABASE_URL, settings.SUPABASE_KEY))

    # Check voice quota
    allowed, reason = await check_voice_limit(user_id, settings.SUPABASE_URL, settings.SUPABASE_KEY)
    if not allowed:
        return {"error": "quota_exceeded", "message": reason}

    # ── 1. Deepgram REST STT ──────────────────────────────────────────────
    content_type = audio.content_type or "audio/webm"
    logger.info("Audio received: %d bytes (%s) user=%s", len(audio_bytes), content_type, user_id)

    client = get_http_client()
    r = await client.post(
        "https://api.deepgram.com/v1/listen"
        "?model=nova-2&language=en-US&smart_format=true",
        headers={
            "Authorization": f"Token {settings.DEEPGRAM_API_KEY}",
            "Content-Type": content_type,
        },
        content=audio_bytes,
    )
    r.raise_for_status()

    alts = (
        r.json()
        .get("results", {})
        .get("channels", [{}])[0]
        .get("alternatives", [])
    )
    transcript = (alts[0].get("transcript", "") if alts else "").strip()
    logger.info("Transcript: %r", transcript)
    if not transcript:
        return {"ignored": True}

    # ── 2. Concurrently: classify intent + recall long-term memories ──────
    async def _safe_classify():
        try:
            return await asyncio.wait_for(
                classify_intent(transcript, settings.GEMINI_API_KEY),
                timeout=1.5,
            )
        except Exception as exc:
            logger.debug("Intent classification failed: %s", exc)
            return {"intent": "general_conversation", "entities": [], "rephrased_queries": []}

    async def _safe_recall():
        try:
            ltm = LongTermMemory(
                user_id=user_id,
                openai_key=settings.OPENAI_API_KEY,
                supabase_url=settings.SUPABASE_URL,
                supabase_key=settings.SUPABASE_KEY,
            )
            return await asyncio.wait_for(
                ltm.get_context_string(transcript),
                timeout=1.5,
            )
        except Exception as exc:
            logger.debug("Memory recall failed: %s", exc)
            return ""

    intent_result, memory_context = await asyncio.gather(
        _safe_classify(), _safe_recall()
    )

    intent    = intent_result.get("intent", "general_conversation")
    entities  = intent_result.get("entities", [])
    queries   = intent_result.get("rephrased_queries", [transcript])
    logger.info("Intent: %s | entities: %s", intent, entities)

    # ── 3. Tool dispatch (web search / financial / document QA) ──────────
    from app.tools.normalizer import ContextPayload
    context = ContextPayload(intent=intent, content="")

    if intent not in ("general_conversation", "memory_operation"):
        try:
            context = await asyncio.wait_for(
                tool_registry.dispatch(
                    intent=intent,
                    entities=entities,
                    queries=queries,
                    user_id=user_id,
                    settings=settings,
                ),
                timeout=4.0,
            )
            logger.info(
                "Context retrieved: %d chars, %d citations",
                len(context.content),
                len(context.citations),
            )
        except Exception as exc:
            logger.warning("Tool dispatch failed: %s", exc)

    # ── 4. Build enriched system prompt ───────────────────────────────────
    system = build_system_prompt()
    if memory_context:
        system += f"\n\n{memory_context}"
    if not context.is_empty():
        system += f"\n\nRelevant information you can draw on (do not cite sources directly):\n{context.content}"

    # ── 5. Gemini LLM ─────────────────────────────────────────────────────
    try:
        history_data = json.loads(history)
    except Exception:
        history_data = []

    contents = history_data + [{"role": "user", "parts": [{"text": transcript}]}]

    gemini = genai.Client(api_key=settings.GEMINI_API_KEY)
    resp = await gemini.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            temperature=0.7,
            max_output_tokens=200,
            thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
        ),
    )
    response_text = (resp.text or "").strip()
    logger.info("Response: %r", response_text[:120])
    if not response_text:
        return {"transcript": transcript, "response": "", "audio": None, "citations": [], "intent": intent}

    # ── 6. Cartesia TTS → WAV ─────────────────────────────────────────────
    client = get_http_client()
    r = await client.post(
        "https://api.cartesia.ai/tts/bytes",
        headers={
            "X-API-Key":        settings.CARTESIA_API_KEY,
            "Cartesia-Version": _CARTESIA_VERSION,
            "Content-Type":     "application/json",
        },
        json={
            "model_id":  "sonic-english",
            "transcript": _strip_md(response_text),
            "voice":     {"mode": "id", "id": _CARTESIA_VOICE_ID},
            "output_format": {
                "container":   "raw",
                "encoding":    "pcm_s16le",
                "sample_rate": _SAMPLE_RATE,
            },
        },
    )
    r.raise_for_status()

    wav_bytes = _pcm_to_wav(r.content)
    audio_b64 = base64.b64encode(wav_bytes).decode()

    # ── 7. Background: save turn + maybe extract memories ─────────────────
    updated_history = history_data + [
        {"role": "user",  "parts": [{"text": transcript}]},
        {"role": "model", "parts": [{"text": response_text}]},
    ]
    asyncio.create_task(
        _background_save(user_id, session_id, transcript, response_text, updated_history)
    )
    asyncio.create_task(
        increment_voice_usage(user_id, 10, settings.SUPABASE_URL, settings.SUPABASE_KEY)
    )

    return {
        "transcript": transcript,
        "response":   response_text,
        "audio":      audio_b64,
        "citations":  [
            {"url": c.url, "title": c.title, "snippet": c.snippet}
            for c in context.citations
        ],
        "intent":     intent,
    }


# ── SSE streaming endpoint ─────────────────────────────────────────────────────

@router.post("/api/voice/stream")
async def voice_stream(
    audio: UploadFile = File(...),
    history: str = Form("[]"),
    user_id: str = Form("guest"),
    session_id: str = Form(""),
):
    """SSE streaming version of the voice endpoint.

    Sends events in order:
      1. transcript  — right after STT (user sees their words ~700ms in)
      2. response    — after LLM (text appears ~2s in)
      3. audio       — after TTS (audio plays ~3s in)
      4. done        — stream ends
    """
    audio_bytes = await audio.read()

    async def event_stream():
        if not audio_bytes:
            yield f"data: {_json.dumps({'type': 'ignored'})}\n\n"
            return

        # ── 1. Deepgram REST STT ──────────────────────────────────────
        content_type = audio.content_type or "audio/webm"
        logger.info("Stream: %d bytes (%s) user=%s", len(audio_bytes), content_type, user_id)

        try:
            client = get_http_client()
            r = await client.post(
                "https://api.deepgram.com/v1/listen"
                "?model=nova-2&language=en-US&smart_format=true",
                headers={
                    "Authorization": f"Token {settings.DEEPGRAM_API_KEY}",
                    "Content-Type": content_type,
                },
                content=audio_bytes,
            )
            r.raise_for_status()
        except Exception as exc:
            logger.error("STT failed: %s", exc)
            yield f"data: {_json.dumps({'type': 'error', 'message': 'STT failed'})}\n\n"
            return

        alts = (
            r.json()
            .get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [])
        )
        transcript_text = (alts[0].get("transcript", "") if alts else "").strip()
        if not transcript_text:
            yield f"data: {_json.dumps({'type': 'ignored'})}\n\n"
            return

        # ── Send transcript immediately ───────────────────────────────
        logger.info("Stream transcript: %r", transcript_text)
        yield f"data: {_json.dumps({'type': 'transcript', 'text': transcript_text})}\n\n"

        # ── 2. Concurrent: intent + memory recall ─────────────────────
        async def _safe_classify():
            try:
                return await asyncio.wait_for(
                    classify_intent(transcript_text, settings.GEMINI_API_KEY),
                    timeout=1.5,
                )
            except Exception as exc:
                logger.debug("Intent failed: %s", exc)
                return {"intent": "general_conversation", "entities": [], "rephrased_queries": []}

        async def _safe_recall():
            try:
                ltm = LongTermMemory(
                    user_id=user_id,
                    openai_key=settings.OPENAI_API_KEY,
                    supabase_url=settings.SUPABASE_URL,
                    supabase_key=settings.SUPABASE_KEY,
                )
                return await asyncio.wait_for(ltm.get_context_string(transcript_text), timeout=1.5)
            except Exception as exc:
                logger.debug("Memory recall failed: %s", exc)
                return ""

        intent_result, memory_context = await asyncio.gather(_safe_classify(), _safe_recall())

        intent   = intent_result.get("intent", "general_conversation")
        entities = intent_result.get("entities", [])
        queries  = intent_result.get("rephrased_queries", [transcript_text])
        logger.info("Stream intent: %s", intent)

        # ── 3. Tool dispatch ──────────────────────────────────────────
        from app.tools.normalizer import ContextPayload
        context = ContextPayload(intent=intent, content="")

        if intent not in ("general_conversation", "memory_operation"):
            try:
                context = await asyncio.wait_for(
                    tool_registry.dispatch(
                        intent=intent,
                        entities=entities,
                        queries=queries,
                        user_id=user_id,
                        settings=settings,
                    ),
                    timeout=4.0,
                )
            except Exception as exc:
                logger.warning("Tool dispatch failed: %s", exc)

        # ── 4. Build system prompt ────────────────────────────────────
        system = build_system_prompt()
        if memory_context:
            system += f"\n\n{memory_context}"
        if not context.is_empty():
            system += f"\n\nRelevant information (do not cite sources directly):\n{context.content}"

        # ── 5. Gemini LLM ─────────────────────────────────────────────
        try:
            history_data = _json.loads(history)
        except Exception:
            history_data = []

        contents = history_data + [{"role": "user", "parts": [{"text": transcript_text}]}]

        try:
            gemini = genai.Client(api_key=settings.GEMINI_API_KEY)
            resp = await gemini.aio.models.generate_content(
                model="models/gemini-2.5-flash",
                contents=contents,
                config=gtypes.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.7,
                    max_output_tokens=200,
                    thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
                ),
            )
            response_text = (resp.text or "").strip()
        except Exception as exc:
            logger.error("LLM failed: %s", exc)
            yield f"data: {_json.dumps({'type': 'error', 'message': 'LLM failed'})}\n\n"
            return

        logger.info("Stream response: %r", response_text[:80])

        # ── Send response text + citations ────────────────────────────
        citations_data = [
            {"url": c.url, "title": c.title, "snippet": c.snippet}
            for c in context.citations
        ]
        yield f"data: {_json.dumps({'type': 'response', 'text': response_text, 'citations': citations_data, 'intent': intent})}\n\n"

        if not response_text:
            yield f"data: {_json.dumps({'type': 'done'})}\n\n"
            return

        # ── 6. Cartesia TTS → WAV ─────────────────────────────────────
        try:
            r = await client.post(
                "https://api.cartesia.ai/tts/bytes",
                headers={
                    "X-API-Key":        settings.CARTESIA_API_KEY,
                    "Cartesia-Version": _CARTESIA_VERSION,
                    "Content-Type":     "application/json",
                },
                json={
                    "model_id":  "sonic-english",
                    "transcript": _strip_md(response_text),
                    "voice":     {"mode": "id", "id": _CARTESIA_VOICE_ID},
                    "output_format": {
                        "container":   "raw",
                        "encoding":    "pcm_s16le",
                        "sample_rate": _SAMPLE_RATE,
                    },
                },
            )
            r.raise_for_status()
            wav_bytes = _pcm_to_wav(r.content)
            audio_b64 = base64.b64encode(wav_bytes).decode()
        except Exception as exc:
            logger.error("TTS failed: %s", exc)
            yield f"data: {_json.dumps({'type': 'done'})}\n\n"
            return

        yield f"data: {_json.dumps({'type': 'audio', 'data': audio_b64})}\n\n"

        # ── 7. Background save ────────────────────────────────────────
        updated_history = history_data + [
            {"role": "user",  "parts": [{"text": transcript_text}]},
            {"role": "model", "parts": [{"text": response_text}]},
        ]
        asyncio.create_task(
            _background_save(user_id, session_id, transcript_text, response_text, updated_history)
        )

        yield f"data: {_json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
