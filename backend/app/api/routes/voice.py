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
from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import StreamingResponse
from google import genai
from google.genai import types as gtypes
from app.config.settings import settings
from app.memory.extractor import extract_memories
from app.memory.long_term import LongTermMemory
from app.memory.short_term import SessionMemory
from app.pipeline.prompts.system_prompt import build_system_prompt
from app.services.usage import check_voice_limit, increment_voice_usage, create_free_plan
from app.services.global_limits import check_global_limit
from app.services.redis import get_redis
from app.tools import registry as tool_registry
from app.tools.intent_classifier import classify_intent

logger = logging.getLogger(__name__)
router = APIRouter()

# Module-level client for connection pooling (reuses TCP connections)
_http_client: httpx.AsyncClient | None = None
_gemini_client: genai.Client | None = None

def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(timeout=30.0)
    return _http_client

def get_gemini_client() -> genai.Client:
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _gemini_client

async def _safe_classify(transcript: str) -> dict:
    """Classify intent with 3s timeout; falls back to general_conversation."""
    try:
        return await asyncio.wait_for(
            classify_intent(transcript, settings.GEMINI_API_KEY),
            timeout=3.0,
        )
    except Exception as exc:
        logger.warning("Intent classification failed (falling back to general_conversation): %s", exc)
        return {"intent": "general_conversation", "entities": [], "rephrased_queries": []}


async def _safe_recall(user_id: str, transcript: str) -> str:
    """Recall long-term memories with 1.5s timeout; returns empty string on failure."""
    try:
        ltm = LongTermMemory(
            user_id=user_id,
            openai_key=settings.OPENAI_API_KEY,
            supabase_url=settings.SUPABASE_URL,
            supabase_key=settings.SUPABASE_KEY,
        )
        return await asyncio.wait_for(ltm.get_context_string(transcript), timeout=1.5)
    except Exception as exc:
        logger.debug("Memory recall failed: %s", exc)
        return ""


_CARTESIA_VOICE_ID   = "5ee9feff-1265-424a-9d7f-8e4d431a12c7"
_CARTESIA_VERSION    = "2024-06-10"
_ELEVENLABS_VOICE_ID = "pNInz6obpgDQGcFmaJgB"   # Adam (pre-made, free plan)
_SAMPLE_RATE         = 22050
_MARKDOWN_RE       = re.compile(
    r"(\*{1,2}|_{1,2}|~~|`+)|^#{1,6}\s+|^[-*+]\s+", re.MULTILINE
)
_SENTENCE_RE       = re.compile(r"(?<=[.!?])\s+")


def _strip_md(text: str) -> str:
    return _MARKDOWN_RE.sub("", text).strip()


async def _tts_chunks(text: str, tts_provider: str, client: httpx.AsyncClient):
    """Async generator yielding base64 PCM audio chunk strings for the given text."""
    clean = _strip_md(text)
    if not clean:
        return

    if tts_provider == "elevenlabs" and settings.ELEVENLABS_API_KEY:
        async with client.stream(
            "POST",
            f"https://api.elevenlabs.io/v1/text-to-speech/{_ELEVENLABS_VOICE_ID}/stream",
            headers={
                "xi-api-key":   settings.ELEVENLABS_API_KEY,
                "Content-Type": "application/json",
            },
            params={"output_format": "pcm_22050"},
            json={
                "text":     clean,
                "model_id": "eleven_flash_v2_5",
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
            },
        ) as tts_r:
            tts_r.raise_for_status()
            async for chunk in tts_r.aiter_bytes(chunk_size=4096):
                if chunk:
                    yield base64.b64encode(chunk).decode()
    else:
        async with client.stream(
            "POST",
            "https://api.cartesia.ai/tts/sse",
            headers={
                "X-API-Key":        settings.CARTESIA_API_KEY,
                "Cartesia-Version": _CARTESIA_VERSION,
                "Content-Type":     "application/json",
            },
            json={
                "model_id":   "sonic-3",
                "transcript": clean,
                "voice": {
                    "mode": "id",
                    "id": _CARTESIA_VOICE_ID,
                    "__experimental_controls": {
                        "speed": "normal",
                        "emotion": ["positivity:high", "curiosity:low"],
                    },
                },
                "output_format": {
                    "container":   "raw",
                    "encoding":    "pcm_s16le",
                    "sample_rate": _SAMPLE_RATE,
                },
            },
        ) as tts_r:
            tts_r.raise_for_status()
            async for line in tts_r.aiter_lines():
                if not line.startswith("data: "):
                    continue
                tts_chunk = json.loads(line[6:])
                if tts_chunk.get("type") == "chunk":
                    yield tts_chunk["data"]
                elif tts_chunk.get("type") == "done":
                    break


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
        await session.save_turn(transcript, response_text, user_id=user_id)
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
    user_id: str = Form("guest"),
    session_id: str = Form(""),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        return {"ignored": True}

    if len(audio_bytes) > 10 * 1024 * 1024:
        return {"error": "audio_too_large", "message": "Audio must be under 10 MB"}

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
    logger.info("Transcript received: %d chars", len(transcript))
    if not transcript:
        return {"ignored": True}

    # ── Global rate limit (all users combined) ────────────────────────
    _redis = get_redis()
    if not await check_global_limit(_redis, settings.GLOBAL_DAILY_CALL_LIMIT):
        return {"error": "service_at_capacity", "message": "Daily usage limit reached. Please try again tomorrow."}

    # ── 2. Concurrently: classify intent + recall long-term memories ──────
    intent_result, memory_context = await asyncio.gather(
        _safe_classify(transcript), _safe_recall(user_id, transcript)
    )

    intent        = intent_result.get("intent", "general_conversation")
    entities      = intent_result.get("entities", [])
    queries       = intent_result.get("rephrased_queries", [transcript])
    gmail_filters = intent_result.get("gmail_filters", {})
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
                    gmail_filters=gmail_filters,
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
        if context.intent in ("gmail_search", "gmail_send", "gmail_reply"):
            # The content already contains a mode-specific LLM instruction
            # baked in by _build_email_context — no need to add another layer here.
            system += f"\n\n{context.content}"
        elif context.intent == "gmail_confirm_send":
            system += (
                "\n\nEmail action result:\n"
                f"{context.content}\n\n"
                "Tell the user what happened in one natural sentence."
            )
        else:
            system += f"\n\nRelevant information you can draw on (do not cite sources directly):\n{context.content}"

    # ── 5. Gemini LLM ─────────────────────────────────────────────────────
    _session = SessionMemory(
        session_id=session_id or user_id,
        redis_url=settings.UPSTASH_REDIS_URL,
        redis_token=settings.UPSTASH_REDIS_TOKEN,
    )
    history_data = await _session.get_gemini_history()

    contents = history_data + [{"role": "user", "parts": [{"text": transcript}]}]

    gemini = get_gemini_client()
    resp = await gemini.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            temperature=0.7,
            max_output_tokens=200,
            thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
            tools=[
                gtypes.Tool(
                    google_search=gtypes.GoogleSearchRetrieval(
                        dynamic_retrieval_config=gtypes.DynamicRetrievalConfig(
                            dynamic_threshold=0.6
                        )
                    )
                )
            ],
        ),
    )
    response_text = (resp.text or "").strip()
    logger.info("Response generated: %d chars", len(response_text))
    if not response_text:
        return {"transcript": transcript, "response": "", "audio": None, "citations": [], "intent": intent}

    # Save updated Gemini history to Redis synchronously
    _updated_history = history_data + [
        {"role": "user", "parts": [{"text": transcript}]},
        {"role": "model", "parts": [{"text": response_text}]},
    ]
    await _session.save_gemini_history(_updated_history)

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
            "model_id":  "sonic-3",
            "transcript": _strip_md(response_text),
            "voice": {
                "mode": "id",
                "id": _CARTESIA_VOICE_ID,
                "__experimental_controls": {
                    "speed": "normal",
                    "emotion": ["positivity:high", "curiosity:low"],
                },
            },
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
    asyncio.create_task(
        _background_save(user_id, session_id, transcript, response_text, _updated_history)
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
    user_id: str = Form("guest"),
    session_id: str = Form(""),
    tts_provider: str = Form("cartesia"),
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
            yield f"data: {json.dumps({'type': 'ignored'})}\n\n"
            return

        if len(audio_bytes) > 10 * 1024 * 1024:
            yield f"data: {json.dumps({'type': 'error', 'message': 'Audio must be under 10 MB'})}\n\n"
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
            yield f"data: {json.dumps({'type': 'error', 'message': 'STT failed'})}\n\n"
            return

        alts = (
            r.json()
            .get("results", {})
            .get("channels", [{}])[0]
            .get("alternatives", [])
        )
        transcript_text = (alts[0].get("transcript", "") if alts else "").strip()
        if not transcript_text:
            yield f"data: {json.dumps({'type': 'ignored'})}\n\n"
            return

        # ── Global rate limit (all users combined) ────────────────────
        _redis = get_redis()
        if not await check_global_limit(_redis, settings.GLOBAL_DAILY_CALL_LIMIT):
            yield f"data: {json.dumps({'type': 'error', 'message': 'Daily usage limit reached. Please try again tomorrow.'})}\n\n"
            return

        # ── Send transcript immediately ───────────────────────────────
        logger.info("Stream transcript received: %d chars", len(transcript_text))
        yield f"data: {json.dumps({'type': 'transcript', 'text': transcript_text})}\n\n"

        # ── 2. Concurrent: intent + memory recall ─────────────────────
        intent_result, memory_context = await asyncio.gather(
            _safe_classify(transcript_text), _safe_recall(user_id, transcript_text)
        )

        intent        = intent_result.get("intent", "general_conversation")
        entities      = intent_result.get("entities", [])
        queries       = intent_result.get("rephrased_queries", [transcript_text])
        gmail_filters = intent_result.get("gmail_filters", {})
        logger.warning("Stream intent: %s | entities: %s | user_id: %s", intent, entities, user_id)

        # ── 3. Tool dispatch ────────────────────────────────────────
        # Most intents now use the unified Gemini tool router (step 5).
        # Only document_qa and financial_data still use the old dispatch
        # path because they have their own retrieval pipelines (Qdrant, Polygon).
        from app.tools.normalizer import ContextPayload
        _OLD_DISPATCH_INTENTS = {"document_qa", "financial_data", "slack_search", "slack_send"}
        context = ContextPayload(intent=intent, content="")

        if intent in _OLD_DISPATCH_INTENTS:
            try:
                context = await asyncio.wait_for(
                    tool_registry.dispatch(
                        intent=intent,
                        entities=entities,
                        queries=queries,
                        user_id=user_id,
                        settings=settings,
                        gmail_filters=gmail_filters,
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
            if context.intent == "gmail_confirm_send":
                system += (
                    "\n\nEmail action result:\n"
                    f"{context.content}\n\n"
                    "Tell the user what happened in one natural sentence."
                )
            else:
                system += f"\n\nRelevant information (do not cite sources directly):\n{context.content}"

        # ── 5. Gemini LLM ─────────────────────────────────────────────
        _session = SessionMemory(
            session_id=session_id or user_id,
            redis_url=settings.UPSTASH_REDIS_URL,
            redis_token=settings.UPSTASH_REDIS_TOKEN,
        )
        history_data = await _session.get_gemini_history()

        contents = history_data + [{"role": "user", "parts": [{"text": transcript_text}]}]

        function_turns: list[dict] = []
        try:
            gemini = get_gemini_client()

            # Intents that clearly need integration tools → unified router
            # Gemini gets all connected tools and decides what to call.
            _TOOL_INTENTS = {
                "gmail_search", "gmail_reply", "gmail_send", "gmail_confirm_send",
                "calendar_read", "calendar_write",
                "notion_search", "notion_write",
                "web_search",
            }

            if intent in _TOOL_INTENTS:
                from app.tools.unified_router import run_with_tools
                response_text, function_turns = await asyncio.wait_for(
                    run_with_tools(contents, system, user_id, settings, gemini),
                    timeout=12.0,
                )

            else:
                # ── Standard path: streaming text + sentence-level TTS ──
                # Stream Gemini text, buffer by sentence, and start TTS
                # on each complete sentence for lower perceived latency.
                _std_config = gtypes.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.7,
                    max_output_tokens=200,
                    thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
                    tools=[
                        gtypes.Tool(
                            google_search=gtypes.GoogleSearchRetrieval(
                                dynamic_retrieval_config=gtypes.DynamicRetrievalConfig(
                                    dynamic_threshold=0.6
                                )
                            )
                        )
                    ],
                )

                text_buffer = ""
                full_response = ""
                tts_started = False

                async for chunk in await gemini.aio.models.generate_content_stream(
                    model="models/gemini-2.5-flash",
                    contents=contents,
                    config=_std_config,
                ):
                    part_text = chunk.text or ""
                    if not part_text:
                        continue
                    text_buffer += part_text

                    # Check for sentence boundaries and TTS each sentence
                    while True:
                        match = _SENTENCE_RE.search(text_buffer)
                        if not match:
                            break
                        sentence = text_buffer[:match.end()].strip()
                        text_buffer = text_buffer[match.end():]
                        if sentence:
                            full_response += sentence + " "
                            try:
                                async for audio_b64 in _tts_chunks(sentence, tts_provider, client):
                                    if not tts_started:
                                        tts_started = True
                                    yield f"data: {json.dumps({'type': 'audio_chunk', 'data': audio_b64})}\n\n"
                            except Exception as tts_exc:
                                logger.warning("Sentence TTS failed: %s", tts_exc)

                # Handle remaining text buffer (last sentence without trailing punctuation)
                remaining = text_buffer.strip()
                if remaining:
                    full_response += remaining
                    try:
                        async for audio_b64 in _tts_chunks(remaining, tts_provider, client):
                            if not tts_started:
                                tts_started = True
                            yield f"data: {json.dumps({'type': 'audio_chunk', 'data': audio_b64})}\n\n"
                    except Exception as tts_exc:
                        logger.warning("Remaining TTS failed: %s", tts_exc)

                response_text = full_response.strip()

                # Send response event and audio_done, then skip to background save
                citations_data = [
                    {"url": c.url, "title": c.title, "snippet": c.snippet}
                    for c in context.citations
                ]
                yield f"data: {json.dumps({'type': 'response', 'text': response_text, 'citations': citations_data, 'intent': intent, 'function_turns': function_turns})}\n\n"
                if tts_started:
                    yield f"data: {json.dumps({'type': 'audio_done'})}\n\n"

                logger.info("Stream response (streaming path): %d chars", len(response_text))

                # Save updated Gemini history to Redis synchronously (before TTS)
                _updated_history = history_data + [
                    {"role": "user",  "parts": [{"text": transcript_text}]},
                    *function_turns,
                    {"role": "model", "parts": [{"text": response_text}]},
                ]
                await _session.save_gemini_history(_updated_history)

                # Background save
                asyncio.create_task(
                    _background_save(user_id, session_id, transcript_text, response_text, _updated_history)
                )
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                return

        except Exception as exc:
            logger.error("LLM failed: %s", exc)
            yield f"data: {json.dumps({'type': 'error', 'message': 'LLM failed'})}\n\n"
            return

        logger.info("Stream response generated: %d chars", len(response_text))

        # ── Send response + function_turns for frontend history ───────
        citations_data = [
            {"url": c.url, "title": c.title, "snippet": c.snippet}
            for c in context.citations
        ]
        yield f"data: {json.dumps({'type': 'response', 'text': response_text, 'citations': citations_data, 'intent': intent, 'function_turns': function_turns})}\n\n"

        if not response_text:
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        # ── 6. TTS — streaming for function-calling paths ────────────
        logger.info("TTS provider requested: %r | key set: %s", tts_provider, bool(settings.ELEVENLABS_API_KEY))
        try:
            async for audio_b64 in _tts_chunks(response_text, tts_provider, client):
                yield f"data: {json.dumps({'type': 'audio_chunk', 'data': audio_b64})}\n\n"
            yield f"data: {json.dumps({'type': 'audio_done'})}\n\n"
        except Exception as exc:
            logger.error("TTS failed: %s", exc)
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        # ── 7. Background save ────────────────────────────────────────
        # Include function_turns between user and model turns so Redis history
        # preserves the full Gemini conversation structure.
        _updated_history = history_data + [
            {"role": "user",  "parts": [{"text": transcript_text}]},
            *function_turns,
            {"role": "model", "parts": [{"text": response_text}]},
        ]
        await _session.save_gemini_history(_updated_history)
        asyncio.create_task(
            _background_save(user_id, session_id, transcript_text, response_text, _updated_history)
        )

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Session history endpoint ───────────────────────────────────────────────────

@router.get("/api/session/history")
async def get_session_history(
    session_id: str = Query(...),
    user_id: str = Query(default="guest"),
    limit: int = Query(default=10),
):
    """Return recent turns from Redis for session history reload on page refresh."""
    try:
        session = SessionMemory(
            session_id=session_id,
            redis_url=settings.UPSTASH_REDIS_URL,
            redis_token=settings.UPSTASH_REDIS_TOKEN,
        )
        raw_turns = await session.get_turns(limit)
    except Exception as exc:
        logger.warning("get_session_history: error — %s", exc)
        return {"turns": []}

    # raw_turns is a flat list of {role, content} dicts (user/assistant pairs)
    # Repack into {user, assistant} objects for frontend consumption
    turns: list[dict] = []
    i = 0
    while i < len(raw_turns):
        turn: dict = {}
        if raw_turns[i].get("role") == "user":
            turn["user"] = raw_turns[i].get("content", "")
            if i + 1 < len(raw_turns) and raw_turns[i + 1].get("role") == "assistant":
                turn["assistant"] = raw_turns[i + 1].get("content", "")
                i += 2
            else:
                i += 1
        elif raw_turns[i].get("role") == "assistant":
            turn["assistant"] = raw_turns[i].get("content", "")
            i += 1
        else:
            i += 1
        if turn:
            turns.append(turn)

    return {"turns": turns}


@router.get("/api/session/list")
async def list_sessions(
    user_id: str = Query(...),
    limit: int = Query(default=20),
):
    """Return a list of the user's recent sessions with preview text."""
    try:
        from upstash_redis.asyncio import Redis
        redis = Redis(url=settings.UPSTASH_REDIS_URL, token=settings.UPSTASH_REDIS_TOKEN)

        idx_key = f"sessions:{user_id}"
        # Get session IDs sorted by timestamp (newest first)
        raw = await redis.zrange(idx_key, 0, limit - 1, withscores=True, rev=True)

        sessions = []
        for session_id, score in raw:
            meta_key = f"session_meta:{session_id}"
            meta = await redis.hgetall(meta_key)
            sessions.append({
                "session_id": session_id,
                "preview": meta.get("preview", "Voice session") if meta else "Voice session",
                "timestamp": score,
            })

        return {"sessions": sessions}
    except Exception as exc:
        logger.warning("list_sessions: error — %s", exc)
        return {"sessions": []}
