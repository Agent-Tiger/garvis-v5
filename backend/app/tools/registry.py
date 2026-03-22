import logging

from app.tools.normalizer import ContextPayload
from app.tools import web_search as _ws_mod
from app.tools import financial as _fin_mod
from app.tools import document_qa as _doc_mod
from app.tools import gmail as _gmail_mod
from app.tools import calendar as _cal_mod
from app.tools import notion as _notion_mod
from app.tools import slack as _slack_mod

logger = logging.getLogger(__name__)


_GMAIL_NOISE = {
    "email", "emails", "inbox", "mail", "message", "messages",
    "summarize", "summary", "latest", "recent", "new", "read",
    "show", "check", "get", "my", "the",
}

def _build_gmail_query(entities: list[str], gmail_filters: dict) -> str:
    """Convert entities + structured filters into a Gmail search query string.

    Always includes `in:inbox` so Gmail returns results newest-first (date sort).
    Without it, any text search term causes relevance-based sort which breaks
    'latest emails' queries.
    """
    from datetime import date, timedelta
    parts = ["in:inbox"]  # always first — guarantees date-desc ordering

    # Filter out noise words that would corrupt Gmail's sort order
    meaningful = [e for e in entities if e.lower() not in _GMAIL_NOISE]
    parts.extend(meaningful)

    sender = gmail_filters.get("from")
    if sender:
        parts.append(f"from:{sender}")
    subject = gmail_filters.get("subject")
    if subject:
        parts.append(f"subject:{subject}")
    after_days = gmail_filters.get("after_days")
    if after_days is not None:
        cutoff = date.today() - timedelta(days=int(after_days))
        parts.append(f"after:{cutoff.strftime('%Y/%m/%d')}")
    if gmail_filters.get("is_unread"):
        parts.append("is:unread")
    if gmail_filters.get("is_starred"):
        parts.append("is:starred")
    if gmail_filters.get("has_attachment"):
        parts.append("has:attachment")
    return " ".join(parts)


def _determine_fetch_mode(entities: list[str], filters: dict) -> str:
    """Map request specificity to a fetch mode.

    read   — specific sender + tight time window (≤1 day)
             → 1 email, full body, read-back instruction
    search — has a sender OR has meaningful topic keywords
             → 5 emails, medium body, search-results instruction
    browse — general inbox overview, no sender, no topic
             → 5 emails, brief body, inbox-briefing instruction
    """
    meaningful = [e for e in entities if e.lower() not in _GMAIL_NOISE]
    has_sender = bool(filters.get("from"))
    has_topic  = bool(meaningful)
    tight_time = (
        filters.get("after_days") is not None
        and int(filters.get("after_days", 99)) <= 1
    )
    if has_sender and tight_time:
        return "read"
    if has_sender or has_topic:
        return "search"
    return "browse"


async def dispatch(
    intent: str,
    entities: list[str],
    queries: list[str],
    user_id: str,
    settings,
    gmail_filters: dict | None = None,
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

        elif intent in ("gmail_search", "gmail_send", "gmail_reply"):
            filters    = gmail_filters or {}
            query      = _build_gmail_query(entities, filters)
            fetch_mode = _determine_fetch_mode(entities, filters)
            logger.info(
                "gmail: query=%r fetch_mode=%s (entities=%s filters=%s)",
                query, fetch_mode, entities, filters,
            )
            return await _gmail_mod.gmail_search(
                query=query,
                user_id=user_id,
                client_id=settings.GMAIL_CLIENT_ID,
                client_secret=settings.GMAIL_CLIENT_SECRET,
                supabase_url=settings.SUPABASE_URL,
                supabase_key=settings.SUPABASE_KEY,
                fetch_mode=fetch_mode,
            )

        elif intent == "gmail_confirm_send":
            # Extract to/subject/body from entities (best effort from context)
            # The actual send params come from context — entities[0]=to, entities[1]=subject
            to = entities[0] if len(entities) > 0 else ""
            subject = entities[1] if len(entities) > 1 else "Following up"
            body = " ".join(entities[2:]) if len(entities) > 2 else queries[0] if queries else ""
            return await _gmail_mod.gmail_confirm_send(
                to=to,
                subject=subject,
                body=body,
                user_id=user_id,
                client_id=settings.GMAIL_CLIENT_ID,
                client_secret=settings.GMAIL_CLIENT_SECRET,
                supabase_url=settings.SUPABASE_URL,
                supabase_key=settings.SUPABASE_KEY,
            )

        elif intent in ("calendar_read", "calendar_write"):
            return await _cal_mod.calendar_query(entities, queries, user_id, settings)

        elif intent == "notion_search":
            query = queries[0] if queries else " ".join(entities)
            return await _notion_mod.notion_search(query, user_id, settings)

        elif intent == "slack_search":
            query = queries[0] if queries else " ".join(entities)
            return await _slack_mod.slack_search(query, user_id, settings)

        elif intent == "slack_send":
            # entities[0] = channel, remaining = message content
            channel = entities[0] if entities else "general"
            message = " ".join(entities[1:]) if len(entities) > 1 else (queries[0] if queries else "")
            return await _slack_mod.slack_send(channel, message, user_id, settings)

        elif intent in ("general_conversation", "memory_operation"):
            return ContextPayload(intent=intent, content="")

        else:
            logger.warning("dispatch: unknown intent '%s', returning empty payload", intent)
            return ContextPayload(intent=intent, content="")

    except Exception as exc:
        logger.error("dispatch: unexpected error for intent '%s' — %s", intent, exc)
        return ContextPayload(intent=intent, content="")
