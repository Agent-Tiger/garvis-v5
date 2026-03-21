"""Google Calendar tool — read and write calendar events.

Uses OAuthTokenManager for token handling.
Scopes: calendar.readonly + calendar.events
"""

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Optional

import httpx

from app.services.oauth_token_manager import get_token_manager
from app.tools.normalizer import ContextPayload

logger = logging.getLogger(__name__)

_CALENDAR_API = "https://www.googleapis.com/calendar/v3/calendars/primary/events"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _not_connected() -> ContextPayload:
    return ContextPayload(
        intent="calendar_read",
        content="[Calendar not connected — tell the user they can connect Google Calendar in Settings]",
    )


def _parse_time_range(time_range: str) -> tuple[str, str]:
    """Convert a named time range to (timeMin, timeMax) ISO strings."""
    now = datetime.now(tz=timezone.utc)
    today = now.date()

    if time_range == "today":
        start = datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
        end = datetime.combine(today, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc)
    elif time_range == "tomorrow":
        tomorrow = today + timedelta(days=1)
        start = datetime.combine(tomorrow, datetime.min.time(), tzinfo=timezone.utc)
        end = datetime.combine(tomorrow, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc)
    elif time_range == "next_week":
        days_until_monday = (7 - today.weekday()) % 7 or 7
        next_monday = today + timedelta(days=days_until_monday)
        next_sunday = next_monday + timedelta(days=6)
        start = datetime.combine(next_monday, datetime.min.time(), tzinfo=timezone.utc)
        end = datetime.combine(next_sunday, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc)
    else:
        # Default: "this_week" — from now through end of Sunday
        days_until_sunday = (6 - today.weekday()) % 7
        end_of_week = today + timedelta(days=days_until_sunday)
        start = now
        end = datetime.combine(end_of_week, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc)

    return start.isoformat(), end.isoformat()


def _format_event(event: dict) -> str:
    """Format a single Calendar event as voice-friendly text."""
    summary = event.get("summary", "Untitled event")

    start_raw = event.get("start", {})
    end_raw = event.get("end", {})

    # All-day events use "date" key; timed events use "dateTime"
    start_str = start_raw.get("dateTime") or start_raw.get("date", "")
    end_str = end_raw.get("dateTime") or end_raw.get("date", "")

    try:
        start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
        time_label = f"{start_dt.strftime('%-I%p').lower()} - {end_dt.strftime('%-I%p').lower()}"
    except Exception:
        time_label = start_str[:10] if start_str else "unknown time"

    attendees = event.get("attendees", [])
    if attendees:
        names = [
            a.get("displayName") or a.get("email", "").split("@")[0]
            for a in attendees
            if not a.get("self")
        ]
        if names:
            attendee_str = " with " + ", ".join(names[:3])
            if len(names) > 3:
                attendee_str += f" and {len(names) - 3} others"
        else:
            attendee_str = ""
    else:
        attendee_str = ""

    return f"{time_label}: {summary}{attendee_str}"


# ── Public tool functions ──────────────────────────────────────────────────────

async def calendar_list_events(
    time_range: str,
    user_id: str,
    settings,
) -> ContextPayload:
    """Fetch events from Google Calendar for a time range."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(
        user_id,
        "calendar",
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
    )
    if not access_token:
        return _not_connected()

    time_min, time_max = _parse_time_range(time_range)

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.get(
                _CALENDAR_API,
                headers={"Authorization": f"Bearer {access_token}"},
                params={
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "singleEvents": "true",
                    "orderBy": "startTime",
                    "maxResults": 10,
                },
            )
            if res.status_code != 200:
                logger.warning("calendar_list_events: API error — %s", res.text)
                return ContextPayload(
                    intent="calendar_read",
                    content="[Calendar fetch failed — tell the user there was an error reaching their calendar]",
                )

            items = res.json().get("items", [])
            if not items:
                return ContextPayload(
                    intent="calendar_read",
                    content=f"[No events found for {time_range}]",
                )

            lines = [_format_event(ev) for ev in items]
            content = f"CALENDAR EVENTS ({time_range.replace('_', ' ')}):\n" + "\n".join(lines)
            return ContextPayload(intent="calendar_read", content=content)

    except Exception as exc:
        logger.error("calendar_list_events: unexpected error — %s", exc)
        return ContextPayload(
            intent="calendar_read",
            content="[Calendar error — tell the user something went wrong]",
        )


async def calendar_create_event(
    title: str,
    start_time: str,
    end_time: str,
    description: str,
    attendees: list[str],
    user_id: str,
    settings,
) -> ContextPayload:
    """Create a calendar event."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(
        user_id,
        "calendar",
        client_id=settings.GMAIL_CLIENT_ID,
        client_secret=settings.GMAIL_CLIENT_SECRET,
    )
    if not access_token:
        return _not_connected()

    event_body: dict = {
        "summary": title,
        "description": description,
        "start": {"dateTime": start_time, "timeZone": "UTC"},
        "end": {"dateTime": end_time, "timeZone": "UTC"},
    }
    if attendees:
        event_body["attendees"] = [{"email": a} for a in attendees]

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                _CALENDAR_API,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=event_body,
            )
            if res.status_code not in (200, 201):
                logger.warning("calendar_create_event: API error — %s", res.text)
                return ContextPayload(
                    intent="calendar_write",
                    content="[Calendar event creation failed — tell the user there was an error]",
                )

        created = res.json()
        html_link = created.get("htmlLink", "")
        return ContextPayload(
            intent="calendar_write",
            content=f"[Calendar event created: '{title}'. {('Link: ' + html_link) if html_link else ''}]",
        )

    except Exception as exc:
        logger.error("calendar_create_event: unexpected error — %s", exc)
        return ContextPayload(
            intent="calendar_write",
            content="[Calendar create error — tell the user something went wrong]",
        )


async def calendar_query(
    entities: list[str],
    queries: list[str],
    user_id: str,
    settings,
) -> ContextPayload:
    """Entry point called by registry — auto-detects whether to read or write."""
    combined = " ".join(entities + queries).lower()

    write_keywords = ("add", "schedule", "book", "create", "block", "set up", "arrange")
    is_write = any(kw in combined for kw in write_keywords)

    if is_write:
        # Best-effort extraction from entities/queries for title and times
        title = entities[0] if entities else (queries[0] if queries else "New event")
        # Use a placeholder time — LLM will have extracted the intent; the user
        # would confirm in a follow-up. We surface the request back to Garvis.
        return ContextPayload(
            intent="calendar_write",
            content=(
                f"CALENDAR CREATE REQUEST:\n"
                f"Title: {title}\n"
                f"Entities: {', '.join(entities)}\n"
                f"Details: {' '.join(queries)}\n\n"
                "Confirm the event details with the user before creating, "
                "then tell them it's been added to their calendar."
            ),
        )

    # Read path — determine time range from entities
    time_range = "this_week"
    for ent in entities:
        ent_lower = ent.lower()
        if ent_lower in ("today", "this_week", "tomorrow", "next_week"):
            time_range = ent_lower
            break
        if "today" in ent_lower:
            time_range = "today"
            break
        if "tomorrow" in ent_lower:
            time_range = "tomorrow"
            break
        if "next week" in ent_lower or "next_week" in ent_lower:
            time_range = "next_week"
            break
        if "this week" in ent_lower or "this_week" in ent_lower:
            time_range = "this_week"
            break

    # Also scan queries for time signals
    if time_range == "this_week":
        for q in queries:
            q_lower = q.lower()
            if "today" in q_lower:
                time_range = "today"
                break
            if "tomorrow" in q_lower:
                time_range = "tomorrow"
                break
            if "next week" in q_lower:
                time_range = "next_week"
                break

    return await calendar_list_events(time_range, user_id, settings)
