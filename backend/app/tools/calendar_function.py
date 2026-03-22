"""Gemini function-calling integration for Google Calendar.

Replaces the stateless inject-into-system-prompt approach with proper tool use.
Gemini decides when/what to fetch or create, and the calendar data lives in the
conversation history — so follow-up questions work naturally:

  Turn 1: "What do I have today?"
          → Gemini calls get_calendar_events(time_range="today")
          → function_call + function_response stored in history
  Turn 2: "Tell me more about the 3pm meeting"
          → Gemini sees event list in history, answers from context
  Turn 3: "Schedule a follow-up with them tomorrow at 2pm"
          → Gemini calls create_calendar_event with extracted details
          → function_turns in history enable "cancel that" type follow-ups
"""

from __future__ import annotations

import logging
from typing import Any

from google.genai import types as gtypes

logger = logging.getLogger(__name__)


# ── Function declarations ─────────────────────────────────────────────────────

_GET_CALENDAR_EVENTS_DECL = gtypes.FunctionDeclaration(
    name="get_calendar_events",
    description=(
        "Fetch events from the user's Google Calendar. "
        "Call when the user asks about their schedule, meetings, events, "
        "or what they have on a specific day or week.\n\n"
        "Map the user's language to the correct time_range value:\n"
        "• 'today' — 'today', 'this morning', 'this afternoon', 'what do I have', "
        "'what's on my calendar', 'any meetings today'\n"
        "• 'tomorrow' — 'tomorrow', 'what do I have tomorrow'\n"
        "• 'this_week' — 'this week', 'my schedule', 'what's coming up', "
        "'rest of the week', 'this week's meetings'\n"
        "• 'next_week' — 'next week', 'what's on next week'"
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "time_range": gtypes.Schema(
                type=gtypes.Type.STRING,
                enum=["today", "tomorrow", "this_week", "next_week"],
                description=(
                    "The time window to fetch events for. "
                    "'today' covers the current day, 'tomorrow' the next day, "
                    "'this_week' from now through end of Sunday, "
                    "'next_week' the full Monday-to-Sunday of the following week."
                ),
            ),
        },
        required=["time_range"],
    ),
)

_CREATE_CALENDAR_EVENT_DECL = gtypes.FunctionDeclaration(
    name="create_calendar_event",
    description=(
        "Create a new event on the user's Google Calendar. "
        "IMPORTANT: Only call this AFTER Garvis has confirmed the event details with "
        "the user and they have said yes or confirmed. For voice, Garvis should read "
        "back the details — title, date, time, attendees — and ask 'shall I add that?' "
        "before calling this function. Never create an event without explicit user confirmation."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "title": gtypes.Schema(
                type=gtypes.Type.STRING,
                description="The event title or name (e.g. 'Lunch with Sarah', 'Team standup').",
            ),
            "start_time": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Event start time as an ISO 8601 UTC datetime string. "
                    "Example: '2026-03-22T14:00:00Z'. "
                    "Always include the 'Z' suffix to indicate UTC."
                ),
            ),
            "end_time": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Event end time as an ISO 8601 UTC datetime string. "
                    "Example: '2026-03-22T15:00:00Z'. "
                    "If the user doesn't specify a duration, default to one hour after start_time."
                ),
            ),
            "description": gtypes.Schema(
                type=gtypes.Type.STRING,
                description="Optional notes or agenda for the event. Use an empty string if none.",
            ),
            "attendees": gtypes.Schema(
                type=gtypes.Type.ARRAY,
                items=gtypes.Schema(type=gtypes.Type.STRING),
                description=(
                    "Email addresses of attendees to invite. "
                    "Use an empty array if no attendees were mentioned."
                ),
            ),
        },
        required=["title", "start_time", "end_time"],
    ),
)

CALENDAR_TOOL = gtypes.Tool(
    function_declarations=[_GET_CALENDAR_EVENTS_DECL, _CREATE_CALENDAR_EVENT_DECL]
)


# ── Function executors ────────────────────────────────────────────────────────

async def _execute_get_calendar_events(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a get_calendar_events function call. Returns the calendar content string."""
    from app.tools import calendar as _calendar

    time_range = args.get("time_range", "today")

    logger.info("calendar_function: get_calendar_events time_range=%s", time_range)

    result = await _calendar.calendar_list_events(
        time_range=time_range,
        user_id=user_id,
        settings=settings,
    )
    return result.content


async def _execute_create_calendar_event(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a create_calendar_event function call. Returns the result content string."""
    from app.tools import calendar as _calendar

    title = args.get("title", "New event")
    start_time = args.get("start_time", "")
    end_time = args.get("end_time", "")
    description = args.get("description", "")
    attendees = args.get("attendees", [])

    logger.info(
        "calendar_function: create_calendar_event title=%r start=%s end=%s attendees=%s",
        title,
        start_time,
        end_time,
        attendees,
    )

    result = await _calendar.calendar_create_event(
        title=title,
        start_time=start_time,
        end_time=end_time,
        description=description,
        attendees=attendees,
        user_id=user_id,
        settings=settings,
    )
    return result.content


# ── Two-pass Gemini call ──────────────────────────────────────────────────────

async def run_with_calendar(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with the Calendar tools available.

    Pass 1: Gemini decides whether it needs calendar data and which function to call.
    Pass 2: If a function call was made, execute it and let Gemini generate
            its final response with the real calendar data.

    Returns:
        (response_text, function_turns)

    function_turns is a list of two history entries:
        [model_fc_turn, user_fr_turn]

    These MUST be stored in conversation history (historyRef on the frontend)
    so that follow-up questions can reference fetched events or created entries.
    For example, "tell me more about the 3pm meeting" works because the event
    list from the prior turn is still in history. If Gemini answered without
    calling any function, function_turns is [].
    """
    _shared = dict(
        temperature=0.7,
        max_output_tokens=200,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
    )

    # ── Pass 1: give Gemini the tools, let it decide ──────────────────────────
    resp1 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            tools=[CALENDAR_TOOL],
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
        # Gemini answered without needing calendar data (e.g. follow-up on prior context)
        logger.info("calendar_function: no function call — Gemini answered from history")
        return (resp1.text or "").strip(), []

    # ── Dispatch to the correct executor ─────────────────────────────────────
    if fc.name == "get_calendar_events":
        calendar_content = await _execute_get_calendar_events(dict(fc.args), user_id, settings)
    elif fc.name == "create_calendar_event":
        calendar_content = await _execute_create_calendar_event(dict(fc.args), user_id, settings)
    else:
        logger.warning("calendar_function: unknown function call %r — ignoring", fc.name)
        return (resp1.text or "").strip(), []

    # Build the two history turns that represent this exchange.
    # Storing these in conversation history is what enables multi-turn calendar
    # references: "tell me more about the 3pm meeting", "cancel that", etc.
    fc_turn = {
        "role": "model",
        "parts": [{"functionCall": {"name": fc.name, "args": dict(fc.args)}}],
    }
    fr_turn = {
        "role": "user",
        "parts": [{"functionResponse": {"name": fc.name, "response": {"content": calendar_content}}}],
    }

    # ── Pass 2: generate final spoken response with calendar data ─────────────
    resp2 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + [fc_turn, fr_turn],
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )

    logger.info("calendar_function: two-pass complete for %s, function_turns stored", fc.name)
    return (resp2.text or "").strip(), [fc_turn, fr_turn]
