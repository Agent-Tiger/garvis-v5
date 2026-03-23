"""Gemini function-calling integration for Notion.

Replaces the stateless inject-into-system-prompt approach with proper tool use.
Gemini decides when/what to fetch, builds its own query, and the Notion data
lives in the conversation history — so follow-up questions work naturally:

  Turn 1: "What does my project plan say?"
          -> Gemini calls search_notion(query="project plan")
          -> finds page with ID, stores fc_turn + fr_turn in history
          -> Gemini then calls read_notion_page(page_id="...") for full content
          -> second fc_turn + fr_turn also stored in history
  Turn 2: "What's the deadline mentioned there?"
          -> Gemini sees full page content in history, answers directly

Write operations are also supported:
  "Create a page called Meeting Notes with today's discussion"
          -> Gemini calls create_notion_page(title="Meeting Notes", content="...")
  "Add a note about the deadline to my project plan"
          -> Gemini calls search_notion -> read_notion_page -> append_to_notion_page

The multi-pass flow supports up to MAX_PASSES sequential function calls,
handling search->read->create/append chains automatically.
"""

from __future__ import annotations

import logging
from typing import Any

from google.genai import types as gtypes

logger = logging.getLogger(__name__)

# Maximum number of sequential function call passes before forcing a text response
_MAX_PASSES = 4


# -- Function declarations ----------------------------------------------------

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

_CREATE_NOTION_PAGE_DECL = gtypes.FunctionDeclaration(
    name="create_notion_page",
    description=(
        "Create a new page in the user's Notion workspace. "
        "Before calling this, ALWAYS confirm the page title and content with the user. "
        "Say something like 'I'll create a page called X with Y — sound good?' and wait for confirmation. "
        "Only call this function after the user confirms. "
        "If parent_page_id is provided, creates as a child of that page; "
        "otherwise creates under the first accessible workspace page."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "title": gtypes.Schema(
                type=gtypes.Type.STRING,
                description="The title for the new Notion page.",
            ),
            "content": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "The text content for the page body. "
                    "Use newlines to separate paragraphs. "
                    "Each line becomes a separate paragraph block."
                ),
            ),
            "parent_page_id": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "Optional. The Notion page ID to create this page under (as a child page). "
                    "Use this when the user specifies a parent page, e.g. from a prior search result. "
                    "If omitted, the page is created under the first accessible workspace page."
                ),
            ),
        },
        required=["title", "content"],
    ),
)

_APPEND_TO_NOTION_PAGE_DECL = gtypes.FunctionDeclaration(
    name="append_to_notion_page",
    description=(
        "Append text content to an existing Notion page. "
        "Before calling this, ALWAYS confirm what you're about to add with the user. "
        "Say something like 'I'll add a note about X to your page Y — want me to go ahead?' "
        "and wait for confirmation. Only call this function after the user confirms. "
        "The page_id typically comes from a prior search_notion or read_notion_page result."
    ),
    parameters=gtypes.Schema(
        type=gtypes.Type.OBJECT,
        properties={
            "page_id": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "The Notion page ID to append content to. "
                    "Format: \"xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx\". "
                    "This should come from a prior search_notion result."
                ),
            ),
            "content": gtypes.Schema(
                type=gtypes.Type.STRING,
                description=(
                    "The text content to append to the page. "
                    "Use newlines to separate paragraphs. "
                    "Each line becomes a separate paragraph block appended at the end."
                ),
            ),
        },
        required=["page_id", "content"],
    ),
)

NOTION_TOOL = gtypes.Tool(
    function_declarations=[
        _SEARCH_NOTION_DECL,
        _READ_NOTION_PAGE_DECL,
        _CREATE_NOTION_PAGE_DECL,
        _APPEND_TO_NOTION_PAGE_DECL,
    ]
)


# -- Function executors --------------------------------------------------------

async def _execute_search_notion(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a search_notion function call. Returns the search result content string."""
    from app.tools import notion as _notion

    query = args.get("query", "")
    filter_type = args.get("filter_type", "page")

    logger.info("notion_function: search_notion query=%r filter_type=%s", query, filter_type)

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


async def _execute_create_notion_page(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute a create_notion_page function call. Returns a success/failure message."""
    from app.tools import notion as _notion

    title = args.get("title", "Untitled")
    content = args.get("content", "")
    parent_page_id = args.get("parent_page_id")

    logger.info(
        "notion_function: create_notion_page title=%r parent=%r content_len=%d",
        title,
        parent_page_id,
        len(content),
    )

    result = await _notion.notion_create_page(
        title=title,
        content=content,
        user_id=user_id,
        settings=settings,
        parent_page_id=parent_page_id,
    )
    return result.content


async def _execute_append_to_notion_page(args: dict[str, Any], user_id: str, settings) -> str:
    """Execute an append_to_notion_page function call. Returns a success/failure message."""
    from app.tools import notion as _notion

    page_id = args.get("page_id", "")
    content = args.get("content", "")

    logger.info(
        "notion_function: append_to_notion_page page_id=%r content_len=%d",
        page_id,
        len(content),
    )

    result = await _notion.notion_append_blocks(
        page_id=page_id,
        content=content,
        user_id=user_id,
        settings=settings,
    )
    return result.content


async def _dispatch(fc, user_id: str, settings) -> str:
    """Dispatch a function call to the correct executor."""
    name = fc.name
    args = dict(fc.args)
    if name == "search_notion":
        return await _execute_search_notion(args, user_id, settings)
    if name == "read_notion_page":
        return await _execute_read_notion_page(args, user_id, settings)
    if name == "create_notion_page":
        return await _execute_create_notion_page(args, user_id, settings)
    if name == "append_to_notion_page":
        return await _execute_append_to_notion_page(args, user_id, settings)
    logger.warning("notion_function: unknown function call %r -- ignoring", name)
    return f"[Unknown function: {name}]"


def _extract_fc(resp):
    """Return the first function_call found in a Gemini response, or None."""
    for candidate in resp.candidates or []:
        for part in candidate.content.parts or []:
            if getattr(part, "function_call", None):
                return part.function_call
    return None


# -- Multi-pass Gemini call ----------------------------------------------------

async def run_with_notion(
    contents: list[dict],
    system: str,
    user_id: str,
    settings,
    gemini_client,
) -> tuple[str, list[dict]]:
    """Run Gemini with Notion tools available.

    Supports multi-step chains like:
      - search -> read (look up a doc and read it)
      - search -> read -> append (find a page, read it, add content)
      - create (create a new page directly)
      - search -> create (find parent, then create child page)

    The loop runs up to MAX_PASSES function calls. Each pass:
      1. Send conversation + function_turns to Gemini with tools
      2. If Gemini returns a function call, execute it and loop
      3. If Gemini returns text, we're done

    Returns:
        (response_text, function_turns)

    function_turns is a flat list of all history entries produced by function
    calls in this session. These MUST be stored in conversation history
    so that follow-up questions work naturally.
    """
    _shared = dict(
        temperature=0.7,
        max_output_tokens=200,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=0),
    )

    function_turns: list[dict] = []

    for pass_num in range(_MAX_PASSES):
        # Give Gemini all tools and let it decide
        resp = await gemini_client.aio.models.generate_content(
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

        fc = _extract_fc(resp)

        if fc is None:
            # Gemini answered with text -- done
            if pass_num == 0:
                logger.info("notion_function: no function call -- Gemini answered from history")
            else:
                logger.info(
                    "notion_function: %d-pass complete, all function_turns stored",
                    pass_num,
                )
            return (resp.text or "").strip(), function_turns

        # Execute the function call
        logger.info(
            "notion_function: pass %d — executing %s",
            pass_num + 1,
            fc.name,
        )
        result_content = await _dispatch(fc, user_id, settings)

        fc_turn = {
            "role": "model",
            "parts": [{"functionCall": {"name": fc.name, "args": dict(fc.args)}}],
        }
        fr_turn = {
            "role": "user",
            "parts": [{"functionResponse": {"name": fc.name, "response": {"content": result_content}}}],
        }
        function_turns.extend([fc_turn, fr_turn])

    # Exhausted all passes — force a final text response without tools
    logger.info(
        "notion_function: max passes (%d) reached — generating final response",
        _MAX_PASSES,
    )
    final_resp = await gemini_client.aio.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=contents + function_turns,
        config=gtypes.GenerateContentConfig(
            system_instruction=system,
            **_shared,
        ),
    )
    return (final_resp.text or "").strip(), function_turns
