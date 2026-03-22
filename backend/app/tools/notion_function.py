"""Gemini function-calling integration for Notion.

Replaces the stateless inject-into-system-prompt approach with proper tool use.
Gemini decides when/what to fetch, builds its own query, and the Notion data
lives in the conversation history — so follow-up questions work naturally:

  Turn 1: "What does my project plan say?"
          → Gemini calls search_notion(query="project plan")
          → finds page with ID, stores fc_turn + fr_turn in history
          → Gemini then calls read_notion_page(page_id="...") for full content
          → second fc_turn + fr_turn also stored in history
  Turn 2: "What's the deadline mentioned there?"
          → Gemini sees full page content in history, answers directly

The search→read two-step pattern is common for Notion: the user usually wants
to know what a specific document says, not just that it exists. Pass 3 handles
this automatically whenever Gemini makes a second sequential function call.
"""

from __future__ import annotations

import logging
from typing import Any

from google.genai import types as gtypes

logger = logging.getLogger(__name__)


# ── Function declarations ─────────────────────────────────────────────────────

_SEARCH_NOTION_DECL = gtypes.FunctionDeclaration(
    name="search_notion",
    description=(
        "Search the user's Notion workspace for pages, notes, and documents. "
        "Call when the user asks to find something in Notion, look up notes, "
        "find a document, or check what's in their workspace. "
        "Returns a list of matching page titles and IDs."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "query": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Search terms. Be specific: \"meeting notes March\", "
                    "\"project roadmap\", \"onboarding doc\". "
                    "Use the user's actual topic keywords."
                ),
            ),
            "filter_type": gtypes.Schema(
                type=gtypes.Type.STRING,
                enum=["page", "database", "all"],
                description=(
                    "\"page\" for notes/docs (default), "
                    "\"database\" for structured data tables, "
                    "\"all\" to search everything."
                ),
            ),
        },
        required=["query"],
    ),
)

_READ_NOTION_PAGE_DECL = gtypes.FunctionDeclaration(
    name="read_notion_page",
    description=(
        "Read the full content of a specific Notion page by its ID. "
        "Call this after search_notion returns results and the user wants to know "
        "what a specific page says. The page_id comes from the search results."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "page_id": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "The Notion page ID from a previous search_notion result. "
                    "Format: \"xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx\""
                ),
            ),
            "page_title": gtypes.Schema(
                type=gtypes.Type.STRING,
                description="The title of the page being read (for context in the response).",
            ),
        },
        required=["page_id"],
    ),
)

NOTION_TOOL = gtypes.Tool(function_declarations=[_SEARCH_NOTION_DECL, _READ_NOTION_PAGE_DECL])


# ── Function executors ────────────────────────────────────────────────────────

async def _execute_search_notion(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a search_notion function call. Returns the search result content string."""
    from app.tools import notion as _notion

    query = args.get("query", "")
    filter_type = args.get("filter_type", "page")

    logger.info("notion_function: search_notion query=%r filter_type=%s", query, filter_type)

    # notion_search currently hardcodes {"value": "page", "property": "object"}.
    # filter_type is accepted here for API consistency and future support —
    # when notion.py gains a filter_type parameter this can pass it through.
    result = await _notion.notion_search(query=query, user_id=user_id, settings=settings)
    return result.content


async def _execute_read_notion_page(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a read_notion_page function call. Returns the page content string."""
    from app.tools import notion as _notion

    page_id = args.get("page_id", "")
    page_title = args.get("page_title", "")

    logger.info(
        "notion_function: read_notion_page page_id=%r page_title=%r",
        page_id,
        page_title,
    )

    result = await _notion.notion_get_page(page_id=page_id, user_id=user_id, settings=settings)
    return result.content


async def _dispatch(fc, user_id: str, settings) -> str:
    """Dispatch a function call to the correct executor."""
    name = fc.name
    args = dict(fc.args)
    if name == "search_notion":
        return await _execute_search_notion(args, user_id, settings)
    if name == "read_notion_page":
        return await _execute_read_notion_page(args, user_id, settings)
    logger.warning("notion_function: unknown function call %r — ignoring", name)
    return f"[Unknown function: {name}]"


def _extract_fc(resp):
    """Return the first function_call found in a Gemini response, or None."""
    for candidate in resp.candidates or []:
        for part in candidate.content.parts or []:
            if getattr(part, "function_call", None):
                return part.function_call
    return None


# ── Multi-pass Gemini call ────────────────────────────────────────────────────

async def run_with_notion(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with Notion tools available (search_notion, read_notion_page).

    Pass 1: Gemini decides whether it needs Notion data and which function to call.
    Pass 2: If a function call was made, execute it and send results back to Gemini.
            Gemini may then make a second function call (e.g. read after search).
    Pass 3: If Pass 2 response also contains a function call (the search→read
            pattern), execute it and generate the final spoken response.

    Returns:
        (response_text, function_turns)

    function_turns is a flat list of all history entries produced by function
    calls in this session, e.g.:
        [model_fc1_turn, user_fr1_turn, model_fc2_turn, user_fr2_turn]

    These MUST be stored in conversation history (historyRef on the frontend)
    so that follow-up questions can reference the fetched Notion content.
    If Gemini answered without fetching anything, function_turns is [].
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
            tools=[NOTION_TOOL],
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
        # Gemini answered without needing Notion data (e.g. follow-up on prior context)
        logger.info("notion_function: no function call — Gemini answered from history")
        return (resp1.text or "").strip(), []

    # ── Execute Pass 1 function call ──────────────────────────────────────────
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
            tools=[NOTION_TOOL],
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
        logger.info("notion_function: single function call complete (%s)", fc1.name)
        return (resp2.text or "").strip(), function_turns

    # ── Execute Pass 2 function call (search→read pattern) ───────────────────
    logger.info(
        "notion_function: second function call detected (%s) — executing Pass 3",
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

    # ── Pass 3: final spoken response with all Notion data in context ─────────
    resp3 = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + function_turns,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )

    logger.info("notion_function: three-pass complete (search→read), all function_turns stored")
    return (resp3.text or "").strip(), function_turns
