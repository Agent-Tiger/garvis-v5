"""Gemini function-calling integration for Gmail.

Replaces the stateless inject-into-system-prompt approach with proper tool use.
Gemini decides when/what to fetch, builds its own query, and the email data
lives in the conversation history — so follow-up questions work naturally:

  Turn 1: "What are my latest emails?"
          → Gemini calls fetch_emails(query="in:inbox", mode="browse")
          → function_call + function_response stored in history
  Turn 2: "Read me the second one"
          → Gemini sees email list in history, calls fetch_emails with read mode
  Turn 3: "Reply to that"
          → Gemini has full thread context, composes reply
"""

from __future__ import annotations

import logging
from typing import Any

from google.genai import types as gtypes

logger = logging.getLogger(__name__)


# ── Function declaration ──────────────────────────────────────────────────────

_FETCH_EMAILS_DECL = gtypes.FunctionDeclaration(
    name="fetch_emails",
    description=(
        "Fetch emails from the user's Gmail inbox. "
        "Call this whenever the user asks about their emails, inbox, or messages, "
        "or needs email context to reply to a thread.\n\n"
        "Choose mode based on what the user needs:\n"
        "• browse — inbox overview, newest 5 emails, thread-deduplicated "
        "(use for 'my latest emails', 'what's in my inbox', 'summarize my emails')\n"
        "• search — filter by sender/topic/date, up to 5 most relevant "
        "(use for 'emails from Sarah', 'anything about the contract', 'unread emails')\n"
        "• read   — full body of one specific email "
        "(use for 'what did Sarah say exactly', 'read me that email', when user wants details)"
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "query": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Gmail search query. Always start with 'in:inbox' to guarantee "
                    "newest-first date ordering (critical — without it Gmail sorts by relevance). "
                    "Append operators as needed:\n"
                    "  from:name        — filter by sender name or email\n"
                    "  after:YYYY/MM/DD — emails after this date\n"
                    "  is:unread        — unread only\n"
                    "  is:starred       — starred only\n"
                    "  has:attachment   — emails with attachments\n"
                    "  keyword          — topic keyword search\n"
                    "Examples:\n"
                    "  'in:inbox' — latest emails\n"
                    "  'in:inbox from:Sarah' — emails from Sarah\n"
                    "  'in:inbox from:Sarah after:2026/03/20 is:unread' — unread from Sarah this week\n"
                    "  'in:inbox contract' — emails mentioning contract"
                ),
            ),
            "mode": gtypes.Schema(
                type=gtypes.Type.STRING,
                enum=["browse", "search", "read"],
                description=(
                    "browse: newest 5, thread-deduplicated, brief previews (150 chars). "
                    "search: up to 5 most relevant, longer previews (300 chars). "
                    "read: single email, full body (900 chars). Use read when user wants details on one email."
                ),
            ),
        },
        required=["query", "mode"],
    ),
)

GMAIL_TOOL = gtypes.Tool(function_declarations=[_FETCH_EMAILS_DECL])


# ── Function executor ─────────────────────────────────────────────────────────

async def _execute_fetch_emails(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a fetch_emails function call. Returns the email content string."""
    from app.tools import gmail as _gmail

    query = args.get("query", "in:inbox")
    mode  = args.get("mode", "browse")

    # Guarantee in:inbox is present — Gemini occasionally omits it
    if "in:inbox" not in query:
        query = f"in:inbox {query}".strip()

    logger.info("gmail_function: fetch_emails query=%r mode=%s", query, mode)

    result = await _gmail.gmail_search(
        query=query,
        user_id=user_id,
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_KEY,
        fetch_mode=mode,
    )
    return result.content


# ── Two-pass Gemini call ──────────────────────────────────────────────────────

async def run_with_gmail(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with the Gmail fetch_emails tool available.

    Pass 1: Gemini decides whether it needs email data and what to fetch.
    Pass 2: If a function call was made, execute it and let Gemini generate
            its final response with the real email data.

    Returns:
        (response_text, function_turns)

    function_turns is a list of two history entries:
        [model_fc_turn, user_fr_turn]

    These MUST be stored in conversation history (historyRef on the frontend)
    so that follow-up questions can reference the fetched emails. If Gemini
    answered without fetching anything, function_turns is [].
    """
    _shared = dict(
        temperature=0.7,
        max_output_tokens=200,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
    )

    # ── Pass 1: give Gemini the tool, let it decide ───────────────────────────
    resp1 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            tools=[GMAIL_TOOL],
            tool_config=gtypes.ToolConfig(
                function_calling_config=gtypes.FunctionCallingConfig(
                    mode=gtypes.FunctionCallingConfigMode.AUTO,
                )
            ),
            **_shared,
        ),
    )

    # Extract function call if present
    fc = None
    for candidate in resp1.candidates or []:
        for part in candidate.content.parts or []:
            if getattr(part, "function_call", None):
                fc = part.function_call
                break
        if fc:
            break

    if fc is None:
        # Gemini answered without needing email data (e.g. follow-up on prior context)
        logger.info("gmail_function: no function call — Gemini answered from history")
        return (resp1.text or "").strip(), []

    # ── Execute fetch_emails ──────────────────────────────────────────────────
    email_content = await _execute_fetch_emails(dict(fc.args), user_id, settings)

    # Build the two history turns that represent this exchange.
    # Storing these in conversation history is what enables multi-turn email
    # references: "read me the second one", "reply to that", etc.
    fc_turn = {
        "role": "model",
        "parts": [{"functionCall": {"name": fc.name, "args": dict(fc.args)}}],
    }
    fr_turn = {
        "role": "user",
        "parts": [{"functionResponse": {"name": fc.name, "response": {"content": email_content}}}],
    }

    # ── Pass 2: generate final spoken response with email data ────────────────
    resp2 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + [fc_turn, fr_turn],
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )

    logger.info("gmail_function: two-pass complete, function_turns stored")
    return (resp2.text or "").strip(), [fc_turn, fr_turn]
