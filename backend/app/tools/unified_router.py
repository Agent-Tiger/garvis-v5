"""Unified Gemini tool routing.

Instead of: classify intent → dispatch to specific tool → call Gemini with that tool's context...
This module gives Gemini ALL available tools at once and lets it decide what to call.

Only used for intents where Gemini function calling is appropriate.
Intents like document_qa (Qdrant) and financial_data (Polygon) still use
the old dispatch path since they have their own retrieval pipelines.

The router checks which integrations the user has connected and only includes
those tools, preventing Gemini from calling tools the user can't access.
"""

from __future__ import annotations

import logging
from typing import Any

from google.genai import types as gtypes

from app.tools.gmail_function import GMAIL_TOOL, _dispatch as _gmail_dispatch, _extract_fc
from app.tools.calendar_function import CALENDAR_TOOL
from app.tools.notion_function import NOTION_TOOL

logger = logging.getLogger(__name__)

_MAX_PASSES = 4

# ── Web search tool declaration ──────────────────────────────────────────────

_WEB_SEARCH_DECL = gtypes.FunctionDeclaration(
    name="web_search",
    description=(
        "Search the web for current information, news, facts, how-to guides, "
        "or anything requiring up-to-date knowledge beyond what you know. "
        "Call this when the user asks about current events, recent news, "
        "specific facts you're unsure about, or anything time-sensitive."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "query": gtypes.Schema(
                type=gtypes.Type.STRING,
                description="Search query — be specific and include key terms.",
            ),
        },
        required=["query"],
    ),
)

WEB_SEARCH_TOOL = gtypes.Tool(function_declarations=[_WEB_SEARCH_DECL])


# ── Function executors ───────────────────────────────────────────────────────

async def _execute_web_search(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a web_search function call using Tavily + Exa."""
    from app.tools.web_search import web_search

    query = args.get("query", "")
    logger.info("unified_router: web_search query=%r", query)

    result = await web_search(
        queries=[query],
        tavily_key=getattr(settings, "TAVILY_API_KEY", None),
        exa_key=getattr(settings, "EXA_API_KEY", None),
    )
    return result.content


async def _execute_calendar(fc, user_id: str, settings) -> str:
    """Dispatch a calendar function call."""
    from app.tools.calendar_function import _execute_get_calendar_events, _execute_create_calendar_event
    name = fc.name
    args = dict(fc.args)
    if name == "get_calendar_events":
        return await _execute_get_calendar_events(args, user_id, settings)
    if name == "create_calendar_event":
        return await _execute_create_calendar_event(args, user_id, settings)
    return f"[Unknown calendar function: {name}]"


async def _execute_notion(fc, user_id: str, settings) -> str:
    """Dispatch a Notion function call."""
    from app.tools.notion_function import _dispatch as _notion_dispatch
    return await _notion_dispatch(fc, user_id, settings)


async def _dispatch_any(fc, user_id: str, settings) -> str:
    """Route any function call to the correct executor."""
    name = fc.name
    args = dict(fc.args)

    # Gmail
    if name in ("fetch_emails", "send_email"):
        return await _gmail_dispatch(fc, user_id, settings)
    # Calendar
    if name in ("get_calendar_events", "create_calendar_event"):
        return await _execute_calendar(fc, user_id, settings)
    # Notion
    if name in ("search_notion", "read_notion_page", "create_notion_page", "append_to_notion_page"):
        return await _execute_notion(fc, user_id, settings)
    # Web search
    if name == "web_search":
        return await _execute_web_search(args, user_id, settings)

    logger.warning("unified_router: unknown function %r", name)
    return f"[Unknown function: {name}]"


# ── Check which tools are available ──────────────────────────────────────────

async def _get_enabled_tools(user_id: str, settings) -> list[gtypes.Tool]:
    """Return list of Gemini tools for integrations the user has connected.

    Uses get_token_row (existence check) rather than get_valid_token (validity check)
    so that expired tokens don't hide tools from Gemini. The actual API call will
    handle refresh/error and return a user-friendly message if needed.
    """
    tools = [WEB_SEARCH_TOOL]  # always available

    try:
        import asyncio
        from app.services.oauth_token_manager import get_token_manager
        token_mgr = get_token_manager(settings)

        gmail_row, cal_row, notion_row = await asyncio.gather(
            token_mgr.get_token_row(user_id, "gmail"),
            token_mgr.get_token_row(user_id, "calendar"),
            token_mgr.get_token_row(user_id, "notion"),
            return_exceptions=True,
        )

        if gmail_row and not isinstance(gmail_row, Exception):
            tools.append(GMAIL_TOOL)
            logger.debug("unified_router: gmail tool enabled for user=%s", user_id)
        if cal_row and not isinstance(cal_row, Exception):
            tools.append(CALENDAR_TOOL)
            logger.debug("unified_router: calendar tool enabled for user=%s", user_id)
        if notion_row and not isinstance(notion_row, Exception):
            tools.append(NOTION_TOOL)
            logger.debug("unified_router: notion tool enabled for user=%s", user_id)

        logger.info("unified_router: enabled tools=%s", [t for t in ["web_search",
            "gmail" if gmail_row and not isinstance(gmail_row, Exception) else None,
            "calendar" if cal_row and not isinstance(cal_row, Exception) else None,
            "notion" if notion_row and not isinstance(notion_row, Exception) else None,
        ] if t])
    except Exception as exc:
        logger.warning("unified_router: tool check error — %s", exc)

    return tools


# ── Multi-pass Gemini call with all tools ────────────────────────────────────

async def run_with_tools(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with ALL available tools and let it decide what to call.

    Multi-pass loop (up to MAX_PASSES):
      1. Send conversation to Gemini with all enabled tools — FORCED to call a function on pass 1
      2. If Gemini returns a function call, execute it and loop (AUTO for pass 2+)
      3. If Gemini returns text, we're done

    Returns:
        (response_text, function_turns)
    """
    enabled_tools = await _get_enabled_tools(user_id, settings)

    _shared = dict(
        temperature=0.7,
        max_output_tokens=300,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
    )

    function_turns: list[dict] = []

    for pass_num in range(_MAX_PASSES):
        # Pass 1: force a function call so Gemini can't hallucinate "I can't access X".
        # Pass 2+: AUTO so Gemini can give a final text response after receiving results.
        fc_mode = (
            gtypes.FunctionCallingConfigMode.ANY
            if pass_num == 0
            else gtypes.FunctionCallingConfigMode.AUTO
        )
        resp = await gemini_client.aio.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=contents + function_turns,
            config=gtypes.GenerateContentConfig(
                system_instruction=system,
                tools=enabled_tools,
                tool_config=gtypes.ToolConfig(
                    function_calling_config=gtypes.FunctionCallingConfig(
                        mode=fc_mode,
                    )
                ),
                **_shared,
            ),
        )

        fc = _extract_fc(resp)

        if fc is None:
            if pass_num == 0:
                logger.info("unified_router: no function call — direct answer")
            else:
                logger.info("unified_router: %d-pass complete", pass_num)
            return (resp.text or "").strip(), function_turns

        logger.info("unified_router: pass %d — executing %s", pass_num + 1, fc.name)
        result_content = await _dispatch_any(fc, user_id, settings)

        fc_turn = {
            "role": "model",
            "parts": [{"functionCall": {"name": fc.name, "args": dict(fc.args)}}],
        }
        fr_turn = {
            "role": "user",
            "parts": [{"functionResponse": {"name": fc.name, "response": {"content": result_content}}}],
        }
        function_turns.extend([fc_turn, fr_turn])

    # Exhausted passes — force final text response
    logger.info("unified_router: max passes reached — forcing text response")
    final_resp = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + function_turns,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )
    return (final_resp.text or "").strip(), function_turns
