"""Slack tool — search messages and post to channels.

Requires the user to have connected their Slack workspace via OAuth.
Tokens are stored in Supabase `user_oauth_tokens` with provider='slack'.
Uses user token (xoxp-) for search, bot token (xoxb-) not needed here.
"""

import logging
from typing import Optional

import httpx

from app.services.oauth_token_manager import get_token_manager
from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_SLACK_API = "https://slack.com/api"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _not_connected() -> ContextPayload:
    return ContextPayload(
        intent="slack_search",
        content="[Slack not connected — tell the user they can connect Slack in Settings]",
    )


def _slack_headers(access_token: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=utf-8",
    }


def _format_message(match: dict) -> str:
    """Format a Slack search match as voice-friendly text."""
    username = match.get("username") or match.get("user", "unknown")
    channel = match.get("channel", {}).get("name", "unknown-channel")
    text = match.get("text", "").strip()
    # Truncate long messages
    if len(text) > 180:
        text = text[:180].rsplit(" ", 1)[0] + "…"
    # Clean up Slack formatting
    import re
    text = re.sub(r"<@[A-Z0-9]+>", "@user", text)
    text = re.sub(r"<#[A-Z0-9]+\|([^>]+)>", r"#\1", text)
    text = re.sub(r"<([^|>]+)\|([^>]+)>", r"\2", text)   # links with text
    text = re.sub(r"<([^>]+)>", r"\1", text)              # bare links
    return f"#{channel} · {username}: {text}"


# ── Public tool functions ──────────────────────────────────────────────────────

async def slack_search(
    query: str,
    user_id: str,
    settings,
    max_results: int = 5,
) -> ContextPayload:
    """Search the user's Slack workspace messages."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(user_id, "slack")
    if not access_token:
        return _not_connected()

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.get(
                f"{_SLACK_API}/search.messages",
                headers=_slack_headers(access_token),
                params={
                    "query": query,
                    "count": max_results,
                    "sort": "timestamp",
                    "sort_dir": "desc",
                },
            )

        data = res.json()
        if not data.get("ok"):
            error = data.get("error", "unknown_error")
            if error in ("not_authed", "invalid_auth", "token_revoked"):
                return _not_connected()
            logger.warning("slack_search: API error — %s", error)
            return ContextPayload(
                intent="slack_search",
                content="[Slack search failed — tell the user there was an error reaching their workspace]",
            )

        matches = data.get("messages", {}).get("matches", [])
        if not matches:
            return ContextPayload(
                intent="slack_search",
                content=f"[No Slack messages found matching: {query}]",
            )

        lines = [_format_message(m) for m in matches]
        content = f"SLACK MESSAGES matching '{query}':\n" + "\n".join(lines)

        citations = []
        for m in matches:
            permalink = m.get("permalink", "")
            channel_name = m.get("channel", {}).get("name", "")
            if permalink:
                citations.append(Citation(
                    url=permalink,
                    title=f"#{channel_name}",
                    snippet=m.get("text", "")[:80],
                ))

        return ContextPayload(intent="slack_search", content=content, citations=citations)

    except Exception as exc:
        logger.error("slack_search: unexpected error — %s", exc)
        return ContextPayload(
            intent="slack_search",
            content="[Slack search error — tell the user something went wrong]",
        )


async def slack_send(
    channel: str,
    message: str,
    user_id: str,
    settings,
) -> ContextPayload:
    """Send a message to a Slack channel after user confirmation.

    Returns a draft for Garvis to read back first.
    """
    # Draft mode — return content for Garvis to read back
    content = (
        f"SLACK MESSAGE DRAFT:\n"
        f"To: #{channel}\n"
        f"Message: {message}\n\n"
        "Read the message back to the user verbatim so they can confirm before sending. "
        "End with: 'Want me to send that?'"
    )
    return ContextPayload(intent="slack_send", content=content)


async def slack_confirm_send(
    channel: str,
    message: str,
    user_id: str,
    settings,
) -> ContextPayload:
    """Actually post a confirmed message to a Slack channel."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(user_id, "slack")
    if not access_token:
        return _not_connected()

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                f"{_SLACK_API}/chat.postMessage",
                headers=_slack_headers(access_token),
                json={"channel": f"#{channel}" if not channel.startswith("#") else channel,
                      "text": message},
            )

        data = res.json()
        if not data.get("ok"):
            error = data.get("error", "unknown_error")
            logger.warning("slack_confirm_send: API error — %s", error)
            return ContextPayload(
                intent="slack_send",
                content="[Slack send failed — tell the user there was an error posting the message]",
            )

        return ContextPayload(
            intent="slack_send",
            content=f"[Slack message sent to #{channel} successfully]",
        )

    except Exception as exc:
        logger.error("slack_confirm_send: unexpected error — %s", exc)
        return ContextPayload(
            intent="slack_send",
            content="[Slack send error — tell the user something went wrong]",
        )
