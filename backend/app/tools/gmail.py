"""Gmail tool — search emails and draft/send messages.

Requires the user to have connected their Gmail account via OAuth.
Tokens are stored in Supabase `user_oauth_tokens`.
"""

import base64
import html as html_lib
import logging
import re
from datetime import datetime, timezone
from typing import Optional

import httpx

from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_REVOKE_URL = "https://oauth2.googleapis.com/revoke"


# ── Token helpers ────────────────────────────────────────────────────────────

async def _get_valid_token(
    user_id: str,
    supabase_url: Optional[str],
    supabase_key: Optional[str],
    client_id: Optional[str],
    client_secret: Optional[str],
) -> Optional[str]:
    """Fetch a valid access token for the user, refreshing if needed.

    Returns the access_token string, or None if the user has no connected account
    or the refresh fails.
    """
    if not supabase_url or not supabase_key:
        logger.warning("gmail: Supabase not configured")
        return None

    headers = {
        "apikey": supabase_key,
        "Authorization": f"Bearer {supabase_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=10) as client:
        # Fetch token row
        res = await client.get(
            f"{supabase_url}/rest/v1/user_oauth_tokens",
            headers=headers,
            params={
                "user_id": f"eq.{user_id}",
                "provider": "eq.gmail",
                "select": "access_token,refresh_token,expires_at",
            },
        )
        if res.status_code != 200 or not res.json():
            return None

        row = res.json()[0]
        access_token: str = row["access_token"]
        refresh_token: Optional[str] = row.get("refresh_token")
        expires_at_str: Optional[str] = row.get("expires_at")

        # Check if expired (within 60s buffer)
        needs_refresh = False
        if expires_at_str:
            try:
                expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
                now = datetime.now(tz=timezone.utc)
                needs_refresh = (expires_at - now).total_seconds() < 60
            except Exception:
                needs_refresh = True

        if needs_refresh:
            if not refresh_token or not client_id or not client_secret:
                logger.warning("gmail: token expired and cannot refresh (missing creds)")
                return None

            refresh_res = await client.post(
                _TOKEN_URL,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
            )
            if refresh_res.status_code != 200:
                logger.warning("gmail: token refresh failed — %s", refresh_res.text)
                return None

            refresh_data = refresh_res.json()
            access_token = refresh_data["access_token"]
            new_expires_in: int = refresh_data.get("expires_in", 3600)
            new_expires_at = datetime.now(tz=timezone.utc)
            new_expires_at = new_expires_at.replace(
                second=new_expires_at.second + new_expires_in
            )

            # Update row in Supabase
            await client.patch(
                f"{supabase_url}/rest/v1/user_oauth_tokens",
                headers=headers,
                params={"user_id": f"eq.{user_id}", "provider": "eq.gmail"},
                json={
                    "access_token": access_token,
                    "expires_at": new_expires_at.isoformat(),
                    "updated_at": datetime.now(tz=timezone.utc).isoformat(),
                },
            )

        return access_token


def _not_connected() -> ContextPayload:
    return ContextPayload(
        intent="gmail_search",
        content="[Gmail not connected — tell the user they can connect Gmail in Settings]",
    )


# ── Message parsing ──────────────────────────────────────────────────────────

def _get_header(headers: list[dict], name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def _decode_part(data: str) -> str:
    """Decode base64url Gmail part data with correct padding."""
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")


def _html_to_text(raw_html: str) -> str:
    """Strip HTML tags and decode entities to get readable plain text."""
    # Remove script/style blocks entirely
    raw_html = re.sub(r"<(script|style)[^>]*>.*?</(script|style)>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
    # Block elements → newline
    raw_html = re.sub(r"<(br|p|div|tr|li)\s*/?>" , "\n", raw_html, flags=re.IGNORECASE)
    raw_html = re.sub(r"</(p|div|tr|li)>"        , "\n", raw_html, flags=re.IGNORECASE)
    # Strip remaining tags
    raw_html = re.sub(r"<[^>]+>", "", raw_html)
    # Decode HTML entities (&amp; &nbsp; etc.)
    raw_html = html_lib.unescape(raw_html)
    # Collapse excessive whitespace
    raw_html = re.sub(r"\n{3,}", "\n\n", raw_html)
    return raw_html.strip()


def _extract_body(payload: dict) -> str:
    """Recursively extract the best plain-text body from a Gmail payload."""
    mime = payload.get("mimeType", "")

    if mime == "text/plain":
        data = payload.get("body", {}).get("data", "")
        return _decode_part(data) if data else ""

    if mime == "text/html":
        data = payload.get("body", {}).get("data", "")
        return _html_to_text(_decode_part(data)) if data else ""

    parts = payload.get("parts", [])

    # Prefer text/plain among siblings
    for part in parts:
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return _decode_part(data)

    # Fall back to text/html among siblings
    for part in parts:
        if part.get("mimeType") == "text/html":
            data = part.get("body", {}).get("data", "")
            if data:
                return _html_to_text(_decode_part(data))

    # Recurse into nested multipart
    for part in parts:
        text = _extract_body(part)
        if text:
            return text

    return ""


def _format_message_compact(msg: dict, body_limit: int = 200) -> str:
    """Format a Gmail message as a compact, voice-optimized one-liner.

    Output: [yesterday] Sarah Chen — Subject: body preview…
    This format is pre-digested so Gemini can brief the user naturally without
    reciting raw email headers or trying to enumerate all results.
    """
    payload = msg.get("payload", {})
    headers = payload.get("headers", [])

    # Extract display name from "John Doe <john@...>" or plain address
    raw_sender = _get_header(headers, "From") or "Unknown"
    name_match = re.match(r'^"?([^"<]+?)"?\s*<', raw_sender)
    sender_display = name_match.group(1).strip() if name_match else raw_sender.split("@")[0]

    # Convert RFC 2822 date to relative/friendly label
    raw_date = _get_header(headers, "Date") or ""
    try:
        from email.utils import parsedate_to_datetime
        from datetime import date as _date
        dt = parsedate_to_datetime(raw_date)
        delta = (_date.today() - dt.date()).days
        if delta == 0:   date_display = "today"
        elif delta == 1: date_display = "yesterday"
        elif delta <= 6: date_display = dt.strftime("%A")       # "Tuesday"
        else:            date_display = dt.strftime("%B %d")    # "March 15"
    except Exception:
        date_display = raw_date[:16] if raw_date else "unknown date"

    subject = _get_header(headers, "Subject") or "(no subject)"

    body = _extract_body(payload).strip()
    body = re.sub(r"\s+", " ", body)   # collapse whitespace before truncating
    if len(body) > body_limit:
        body = body[:body_limit].rsplit(" ", 1)[0] + "…"
    if not body:
        body = msg.get("snippet", "").strip()

    return f"[{date_display}] {sender_display} — {subject}: {body}"


# ── Public tool functions ────────────────────────────────────────────────────

async def gmail_search(
    query: str,
    user_id: str,
    client_id: Optional[str],
    client_secret: Optional[str],
    supabase_url: Optional[str],
    supabase_key: Optional[str],
    max_results: int = 3,
    body_limit: int = 200,
) -> ContextPayload:
    """Search the user's Gmail inbox and return voice-optimized compact summaries.

    query: Gmail search syntax (built by registry._build_gmail_query).
    max_results: 3 for scan/overview, 1 for specific read.
    body_limit: 200 chars for scan, 600 for specific read.
    """
    access_token = await _get_valid_token(
        user_id, supabase_url, supabase_key, client_id, client_secret
    )
    if not access_token:
        return _not_connected()

    auth_headers = {"Authorization": f"Bearer {access_token}"}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            # Search for message IDs
            search_res = await client.get(
                f"{_GMAIL_API}/messages",
                headers=auth_headers,
                params={"q": query, "maxResults": max_results},
            )
            if search_res.status_code != 200:
                logger.warning("gmail_search: list failed — %s", search_res.text)
                return ContextPayload(
                    intent="gmail_search",
                    content="[Gmail search failed — tell the user there was an error reaching their inbox]",
                )

            messages = search_res.json().get("messages", [])
            if not messages:
                return ContextPayload(
                    intent="gmail_search",
                    content=f"[No emails found matching: {query}]",
                )

            # Fetch full messages in parallel
            import asyncio

            async def _fetch(msg_id: str) -> Optional[dict]:
                r = await client.get(
                    f"{_GMAIL_API}/messages/{msg_id}",
                    headers=auth_headers,
                    params={"format": "full"},
                )
                return r.json() if r.status_code == 200 else None

            fetched = await asyncio.gather(*[_fetch(m["id"]) for m in messages])
            valid = [m for m in fetched if m]

        if not valid:
            return ContextPayload(intent="gmail_search", content="[Could not fetch email content]")

        formatted_parts = [_format_message_compact(m, body_limit) for m in valid]
        content = "EMAILS:\n" + "\n".join(formatted_parts)

        citations = []
        for m in valid:
            payload = m.get("payload", {})
            headers = payload.get("headers", [])
            subject = _get_header(headers, "Subject") or "(no subject)"
            sender = _get_header(headers, "From") or ""
            citations.append(Citation(
                url=f"https://mail.google.com/mail/u/0/#inbox/{m['id']}",
                title=subject,
                snippet=sender,
            ))

        return ContextPayload(intent="gmail_search", content=content, citations=citations)

    except Exception as exc:
        logger.error("gmail_search: unexpected error — %s", exc)
        return ContextPayload(
            intent="gmail_search",
            content="[Gmail search error — tell the user something went wrong]",
        )


async def gmail_send(
    draft_context: str,
    user_id: str,
    client_id: Optional[str],
    client_secret: Optional[str],
    supabase_url: Optional[str],
    supabase_key: Optional[str],
    thread_id: Optional[str] = None,
) -> ContextPayload:
    """Draft an email and return the draft text for Garvis to read back.

    Does NOT send automatically. Returns the draft so Garvis reads it aloud.
    A follow-up 'send it' / 'yes' turn triggers the actual send.
    """
    access_token = await _get_valid_token(
        user_id, supabase_url, supabase_key, client_id, client_secret
    )
    if not access_token:
        return _not_connected()

    # We return the draft context to Garvis to compose and read back.
    # The actual draft creation / send happens after user confirmation.
    content = (
        f"GMAIL DRAFT REQUEST:\n{draft_context}\n\n"
        "Read the draft back to the user verbatim so they can confirm before sending. "
        "End with: 'Want me to send that?'"
    )
    return ContextPayload(intent="gmail_send", content=content)


async def gmail_confirm_send(
    to: str,
    subject: str,
    body: str,
    user_id: str,
    client_id: Optional[str],
    client_secret: Optional[str],
    supabase_url: Optional[str],
    supabase_key: Optional[str],
    thread_id: Optional[str] = None,
) -> ContextPayload:
    """Actually send a composed email after user confirmation."""
    access_token = await _get_valid_token(
        user_id, supabase_url, supabase_key, client_id, client_secret
    )
    if not access_token:
        return _not_connected()

    # Build RFC 2822 message
    raw_msg = f"To: {to}\r\nSubject: {subject}\r\n\r\n{body}"
    encoded = base64.urlsafe_b64encode(raw_msg.encode()).decode()

    body_json: dict = {"raw": encoded}
    if thread_id:
        body_json["threadId"] = thread_id

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                f"{_GMAIL_API}/messages/send",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=body_json,
            )
            if res.status_code not in (200, 201):
                logger.warning("gmail_confirm_send: failed — %s", res.text)
                return ContextPayload(
                    intent="gmail_send",
                    content="[Email send failed — tell the user there was an error]",
                )

        return ContextPayload(
            intent="gmail_send",
            content=f"[Email sent successfully to {to}]",
        )
    except Exception as exc:
        logger.error("gmail_confirm_send: unexpected error — %s", exc)
        return ContextPayload(
            intent="gmail_send",
            content="[Email send error — tell the user something went wrong]",
        )
