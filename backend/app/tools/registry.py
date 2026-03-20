import logging

from app.tools.normalizer import ContextPayload
from app.tools import web_search as _ws_mod
from app.tools import financial as _fin_mod
from app.tools import document_qa as _doc_mod

logger = logging.getLogger(__name__)


async def dispatch(
    intent: str,
    entities: list[str],
    queries: list[str],
    user_id: str,
    settings,
) -> ContextPayload:
    """Dispatch to the right tool based on intent.

    Returns an empty ContextPayload for general_conversation and memory_operation,
    and for any unknown intent.
    """
    try:
        if intent == "web_search":
            return await _ws_mod.web_search(
                queries,
                settings.TAVILY_API_KEY,
                settings.EXA_API_KEY,
            )

        elif intent == "financial_data":
            return await _fin_mod.financial_data(
                entities,
                settings.POLYGON_API_KEY,
            )

        elif intent == "document_qa":
            query = queries[0] if queries else ""
            return await _doc_mod.document_qa(
                query,
                user_id,
                settings.OPENAI_API_KEY,
                settings.QDRANT_URL,
                settings.QDRANT_API_KEY,
            )

        elif intent in ("general_conversation", "memory_operation"):
            return ContextPayload(intent=intent, content="")

        else:
            logger.warning("dispatch: unknown intent '%s', returning empty payload", intent)
            return ContextPayload(intent=intent, content="")

    except Exception as exc:
        logger.error("dispatch: unexpected error for intent '%s' — %s", intent, exc)
        return ContextPayload(intent=intent, content="")
