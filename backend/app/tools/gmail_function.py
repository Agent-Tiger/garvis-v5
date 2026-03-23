"""Gemini function-calling integration for Gmail.

Replaces the stateless inject-into-system-prompt approach with proper tool use.
Gemini decides when/what to fetch, builds its own query, and the email data
lives in the conversation history — so follow-up questions work naturally:

  Turn 1: "What are my latest emails?"
          → Gemini calls fetch_emails(query="in:inbox", mode="browse")
          → function_call + function_response stored in history
  Turn 2: "Read me the second one"
          → Gemini sees email list in history, calls fetch_emails with read mode
  Turn 3: "Reply to that saying I'll be there"
          → Gemini may call fetch_emails to find the thread, then send_email to reply
          → multi-pass flow (fetch → send) handled automatically

The send_email function supports both new emails and replies. The function
declaration instructs Gemini to confirm with the user before actually sending —
critical for voice where the user needs to hear the draft read back first.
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

_SEND_EMAIL_DECL = gtypes.FunctionDeclaration(
    name="send_email",
    description=(
        "Send an email from the user's Gmail account, or reply to an existing thread. "
        "IMPORTANT: Only call this AFTER Garvis has confirmed the email details with "
        "the user and they have said yes or confirmed. For voice, Garvis MUST read "
        "back the details — recipient, subject, body summary — and ask 'shall I send it?' "
        "or 'want me to send that?' before calling this function. "
        "Never send an email without explicit user confirmation.\n\n"
        "For replies: first call fetch_emails to find the thread, then use the "
        "reply_to_message_id from the search results to thread the reply correctly."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "to": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Recipient email address(es). For multiple recipients, "
                    "separate with commas: 'alice@example.com, bob@example.com'. "
                    "If the user only says a name (e.g. 'Sarah'), check conversation "
                    "history for her email address from a previous fetch_emails result."
                ),
            ),
            "subject": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Email subject line. For replies, prefix with 'Re: ' followed "
                    "by the original subject from the thread."
                ),
            ),
            "body": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "The email body text. Write naturally as the user would — "
                    "no formal headers or signatures unless the user asked for them. "
                    "Keep it concise and conversational."
                ),
            ),
            "reply_to_message_id": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Optional. The Gmail message ID to reply to, from a previous "
                    "fetch_emails result. Include this to thread the reply correctly. "
                    "Omit for new emails (not replies)."
                ),
            ),
        },
        required=["to", "subject", "body"],
    ),
)

GMAIL_TOOL = gtypes.Tool(function_declarations=[_FETCH_EMAILS_DECL, _SEND_EMAIL_DECL])


# ── Function executors ────────────────────────────────────────────────────────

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


async def _execute_send_email(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a send_email function call. Sends via Gmail API and returns result string."""
    from app.tools import gmail as _gmail

    to = args.get("to", "")
    subject = args.get("subject", "")
    body = args.get("body", "")
    reply_to_message_id = args.get("reply_to_message_id")

    logger.info(
        "gmail_function: send_email to=%r subject=%r reply_to=%r",
        to, subject, reply_to_message_id,
    )

    result = await _gmail.gmail_confirm_send(
        to=to,
        subject=subject,
        body=body,
        user_id=user_id,
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_KEY,
        thread_id=reply_to_message_id,
    )
    return result.content


async def _dispatch(fc, user_id: str, settings) -> str:
    """Dispatch a function call to the correct executor."""
    name = fc.name
    args = dict(fc.args)
    if name == "fetch_emails":
        return await _execute_fetch_emails(args, user_id, settings)
    if name == "send_email":
        return await _execute_send_email(args, user_id, settings)
    logger.warning("gmail_function: unknown function call %r — ignoring", name)
    return f"[Unknown function: {name}]"


def _extract_fc(resp):
    """Return the first function_call found in a Gemini response, or None."""
    for candidate in resp.candidates or []:
        for part in candidate.content.parts or []:
            if getattr(part, "function_call", None):
                return part.function_call
    return None


# ── Multi-pass Gemini call ───────────────────────────────────────────────────

async def run_with_gmail(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with Gmail tools available (fetch_emails, send_email).

    Pass 1: Gemini decides whether it needs email data and which function to call.
    Pass 2: If a function call was made, execute it and send results back to Gemini.
            Gemini may then make a second function call (e.g. fetch → send for replies).
    Pass 3: If Pass 2 response also contains a function call (the fetch→send
            pattern), execute it and generate the final spoken response.

    Common flows:
      - "What are my latest emails?" → fetch_emails (one pass)
      - "Send an email to john@x.com about lunch" → Gemini confirms first (text),
        then on user "yes" → send_email (one pass)
      - "Reply to Sarah's email saying I'll be there" → fetch_emails to find thread,
        then send_email to reply (two function calls, three passes)

    Returns:
        (response_text, function_turns)

    function_turns is a flat list of all history entries produced by function
    calls in this session, e.g.:
        [model_fc1_turn, user_fr1_turn, model_fc2_turn, user_fr2_turn]

    These MUST be stored in conversation history (historyRef on the frontend)
    so that follow-up questions can reference the fetched emails. If Gemini
    answered without fetching anything, function_turns is [].
    """
    _shared = dict(
        temperature=0.7,
        max_output_tokens=200,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
    )

    # ── Pass 1: give Gemini both tools, let it decide ─────────────────────────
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

    fc1 = _extract_fc(resp1)

    if fc1 is None:
        # Gemini answered without needing email data (e.g. follow-up on prior context)
        logger.info("gmail_function: no function call — Gemini answered from history")
        return (resp1.text or "").strip(), []

    # ── Execute Pass 1 function call ─────────────────────────────────────────
    content1 = await _dispatch(fc1, user_id, settings)

    fc1_turn = {
        "role": "model",
        "parts": [{"functionCall": {"name": fc1.name, "args": dict(fc1.args)}}],
    }
    fr1_turn = {
        "role": "user",
        "parts": [{"functionResponse": {"name": fc1.name, "response": {"content": content1}}}],
    }

    function_turns: list[dict] = [fc1_turn, fr1_turn]

    # ── Pass 2: send result back, Gemini may answer or make a second call ─────
    resp2 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + function_turns,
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

    fc2 = _extract_fc(resp2)

    if fc2 is None:
        # Gemini answered after the first tool call — single-step complete
        logger.info("gmail_function: single function call complete (%s)", fc1.name)
        return (resp2.text or "").strip(), function_turns

    # ── Execute Pass 2 function call (fetch→send pattern) ────────────────────
    logger.info(
        "gmail_function: second function call detected (%s) — executing Pass 3",
        fc2.name,
    )

    content2 = await _dispatch(fc2, user_id, settings)

    fc2_turn = {
        "role": "model",
        "parts": [{"functionCall": {"name": fc2.name, "args": dict(fc2.args)}}],
    }
    fr2_turn = {
        "role": "user",
        "parts": [{"functionResponse": {"name": fc2.name, "response": {"content": content2}}}],
    }

    function_turns.extend([fc2_turn, fr2_turn])

    # ── Pass 3: final spoken response with all Gmail data in context ──────────
    resp3 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + function_turns,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )

    logger.info("gmail_function: three-pass complete (%s→%s), all function_turns stored", fc1.name, fc2.name)
    return (resp3.text or "").strip(), function_turns
