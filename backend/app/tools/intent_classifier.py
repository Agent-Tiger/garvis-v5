import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are an intent classifier for a voice AI assistant. Classify the user's message into exactly one of these intents:
- web_search: questions about current events, news, recent information, general facts
- financial_data: stock prices, market data, trading, financial metrics (e.g. "what's Apple trading at")
- document_qa: questions about uploaded documents or files. Use this when the user refers to "the document", "the file", "my paper", "the PDF", "what I uploaded", "the report", "the essay", "the homework", or any question that implies they want info from something they shared. When in doubt and a document reference is plausible, prefer document_qa over general_conversation.
- memory_operation: questions about past conversations or personal history (e.g. "what did we talk about last time")
- general_conversation: everything else — explanations, opinions, creative tasks, general knowledge

Also extract:
- entities: specific named things (tickers, company names, topics) mentioned
- rephrased_queries: 1-3 search-ready versions of the question (for web/doc search)

Respond ONLY with valid JSON in this exact format:
{"intent": "<label>", "entities": ["...", "..."], "rephrased_queries": ["...", "..."]}

Examples:
"what's in the news today" → {"intent": "web_search", "entities": [], "rephrased_queries": ["latest news today", "current news headlines"]}
"what's Apple trading at" → {"intent": "financial_data", "entities": ["AAPL"], "rephrased_queries": ["Apple stock price"]}
"what does my document say about climate" → {"intent": "document_qa", "entities": ["climate"], "rephrased_queries": ["climate change"]}
"summarize the document" → {"intent": "document_qa", "entities": [], "rephrased_queries": ["document summary"]}
"what are the main points in the file" → {"intent": "document_qa", "entities": [], "rephrased_queries": ["main points in file"]}
"what did we talk about last time" → {"intent": "memory_operation", "entities": [], "rephrased_queries": []}
"explain quantum computing" → {"intent": "general_conversation", "entities": ["quantum computing"], "rephrased_queries": []}"""

_FALLBACK: dict[str, Any] = {
    "intent": "general_conversation",
    "entities": [],
    "rephrased_queries": [],
}


async def classify_intent(transcript: str, gemini_api_key: str) -> dict[str, Any]:
    """Classify the intent of a user transcript using Gemini Flash.

    Returns a dict with keys: intent, entities, rephrased_queries.
    Falls back to general_conversation on any error.
    """
    if not gemini_api_key or not transcript.strip():
        return dict(_FALLBACK)

    try:
        from google import genai
        from google.genai import types as gtypes

        client = genai.Client(api_key=gemini_api_key)

        response = await client.aio.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=f"{_SYSTEM_PROMPT}\n\nUser message: {transcript}",
            config=gtypes.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0,
                max_output_tokens=256,
                thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
            ),
        )

        raw = response.text.strip() if response.text else ""
        if not raw:
            logger.warning("intent_classifier: empty response from Gemini")
            return dict(_FALLBACK)

        parsed = json.loads(raw)

        # Validate shape
        intent = parsed.get("intent", "general_conversation")
        valid_intents = {
            "web_search",
            "financial_data",
            "document_qa",
            "memory_operation",
            "general_conversation",
        }
        if intent not in valid_intents:
            intent = "general_conversation"

        return {
            "intent": intent,
            "entities": parsed.get("entities", []) or [],
            "rephrased_queries": parsed.get("rephrased_queries", []) or [],
        }

    except json.JSONDecodeError as exc:
        logger.warning("intent_classifier: JSON decode error — %s", exc)
        return dict(_FALLBACK)
    except Exception as exc:
        logger.warning("intent_classifier: unexpected error — %s", exc)
        return dict(_FALLBACK)
