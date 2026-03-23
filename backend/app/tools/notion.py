"""Notion tool — search, read, create, and append to pages.

Requires the user to have connected their Notion workspace via OAuth.
Tokens are stored in Supabase `user_oauth_tokens` with provider='notion'.
Notion access tokens do not expire (no refresh needed).
"""

import logging
from typing import Optional

import httpx

from app.services.oauth_token_manager import get_token_manager
from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_NOTION_API = "https://api.notion.com/v1"
_NOTION_VERSION = "2022-06-28"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _not_connected() -> ContextPayload:
    return ContextPayload(
        intent="notion_search",
        content="[Notion not connected — tell the user they can connect Notion in Settings]",
    )


def _notion_headers(access_token: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
        "Notion-Version": _NOTION_VERSION,
        "Content-Type": "application/json",
    }


def _extract_plain_text(rich_text: list) -> str:
    """Extract plain text from Notion rich_text array."""
    return "".join(rt.get("plain_text", "") for rt in rich_text)


def _format_result(result: dict) -> tuple[str, str]:
    """Format a Notion search result as (title, snippet). Returns (title, url)."""
    obj_type = result.get("object", "")
    url = result.get("url", "")

    if obj_type == "page":
        props = result.get("properties", {})
        # Try common title property names
        title = ""
        for key in ("Name", "Title", "title", "name"):
            if key in props:
                title_prop = props[key]
                if title_prop.get("type") == "title":
                    title = _extract_plain_text(title_prop.get("title", []))
                    break
        if not title:
            # Fallback: check top-level title for database pages
            title_arr = result.get("title", [])
            if title_arr:
                title = _extract_plain_text(title_arr)
        return title or "Untitled page", url

    elif obj_type == "database":
        title_arr = result.get("title", [])
        title = _extract_plain_text(title_arr) if title_arr else "Untitled database"
        return title, url

    return "Untitled", url


# ── Public tool functions ──────────────────────────────────────────────────────

async def notion_search(
    query: str,
    user_id: str,
    settings,
    max_results: int = 5,
) -> ContextPayload:
    """Search the user's Notion workspace for pages and databases matching query."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(
        user_id,
        "notion",
        # Notion tokens don't expire so no client_id/secret needed for refresh
    )
    if not access_token:
        return _not_connected()

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.post(
                f"{_NOTION_API}/search",
                headers=_notion_headers(access_token),
                json={
                    "query": query,
                    "page_size": max_results,
                    "filter": {"value": "page", "property": "object"},
                },
            )

            if res.status_code == 401:
                return _not_connected()

            if res.status_code != 200:
                logger.warning("notion_search: API error %s — %s", res.status_code, res.text[:200])
                return ContextPayload(
                    intent="notion_search",
                    content="[Notion search failed — tell the user there was an error reaching their workspace]",
                )

            results = res.json().get("results", [])

            if not results:
                return ContextPayload(
                    intent="notion_search",
                    content=f"[No Notion pages found matching: {query}]",
                )

            lines = []
            citations = []
            for r in results:
                title, url = _format_result(r)
                lines.append(f"• {title}")
                if url:
                    citations.append(Citation(url=url, title=title, snippet="Notion page"))

            content = f"NOTION PAGES matching '{query}':\n" + "\n".join(lines)
            return ContextPayload(intent="notion_search", content=content, citations=citations)

    except Exception as exc:
        logger.error("notion_search: unexpected error — %s", exc)
        return ContextPayload(
            intent="notion_search",
            content="[Notion search error — tell the user something went wrong]",
        )


async def notion_get_page(
    page_id: str,
    user_id: str,
    settings,
) -> ContextPayload:
    """Fetch the content of a specific Notion page."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(user_id, "notion")
    if not access_token:
        return _not_connected()

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            # Get page metadata
            page_res = await client.get(
                f"{_NOTION_API}/pages/{page_id}",
                headers=_notion_headers(access_token),
            )
            if page_res.status_code != 200:
                return ContextPayload(
                    intent="notion_search",
                    content="[Could not fetch Notion page]",
                )

            # Get block children (page content)
            blocks_res = await client.get(
                f"{_NOTION_API}/blocks/{page_id}/children",
                headers=_notion_headers(access_token),
                params={"page_size": 20},
            )

        page_data = page_res.json()
        title, url = _format_result(page_data)

        content_lines = [f"NOTION PAGE: {title}"]
        if blocks_res.status_code == 200:
            blocks = blocks_res.json().get("results", [])
            for block in blocks:
                b_type = block.get("type", "")
                b_content = block.get(b_type, {})
                rich_text = b_content.get("rich_text", [])
                text = _extract_plain_text(rich_text)
                if text.strip():
                    content_lines.append(text.strip())

        citations = [Citation(url=url, title=title, snippet="Notion page")] if url else []
        return ContextPayload(
            intent="notion_search",
            content="\n".join(content_lines[:15]),  # limit to first 15 blocks
            citations=citations,
        )

    except Exception as exc:
        logger.error("notion_get_page: unexpected error — %s", exc)
        return ContextPayload(
            intent="notion_search",
            content="[Notion page fetch error — tell the user something went wrong]",
        )


async def notion_create_page(
    title: str,
    content: str,
    user_id: str,
    settings,
    parent_page_id: Optional[str] = None,
) -> ContextPayload:
    """Create a new page in the user's Notion workspace.

    If parent_page_id is provided, creates as a child page of that page.
    Otherwise auto-discovers the first accessible workspace page as parent.
    """
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(user_id, "notion")
    if not access_token:
        return _not_connected()

    # Build content blocks from text — split on newlines for multiple paragraphs
    blocks = []
    for paragraph in content.split("\n"):
        paragraph = paragraph.strip()
        if paragraph:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": paragraph}}]
                },
            })

    page_payload: dict = {
        "parent": {"type": "page_id", "page_id": parent_page_id or ""},
        "properties": {
            "title": {
                "title": [{"type": "text", "text": {"content": title}}]
            }
        },
    }
    if blocks:
        page_payload["children"] = blocks

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            # If no parent_page_id, search for a top-level page to use as parent
            if not parent_page_id:
                search_res = await client.post(
                    f"{_NOTION_API}/search",
                    headers=_notion_headers(access_token),
                    json={"page_size": 1, "filter": {"value": "page", "property": "object"}},
                )
                if search_res.status_code == 200:
                    results = search_res.json().get("results", [])
                    if results:
                        workspace_page_id = results[0]["id"]
                        page_payload["parent"] = {"type": "page_id", "page_id": workspace_page_id}
                    else:
                        return ContextPayload(
                            intent="notion_write",
                            content="[No accessible Notion pages found — tell the user the integration needs access to at least one page]",
                        )
                else:
                    return ContextPayload(
                        intent="notion_write",
                        content="[Could not access Notion workspace — tell the user to check their Notion connection]",
                    )

            res = await client.post(
                f"{_NOTION_API}/pages",
                headers=_notion_headers(access_token),
                json=page_payload,
            )

            if res.status_code == 401:
                return _not_connected()

            if res.status_code not in (200, 201):
                error_body = res.text[:300]
                logger.warning("notion_create_page: API error %s — %s", res.status_code, error_body)
                return ContextPayload(
                    intent="notion_write",
                    content=f"[Notion page creation failed (HTTP {res.status_code}) — tell the user there was an error creating the page]",
                )

            page_data = res.json()
            page_url = page_data.get("url", "")
            page_id = page_data.get("id", "")

            citations = [Citation(url=page_url, title=title, snippet="Newly created Notion page")] if page_url else []
            return ContextPayload(
                intent="notion_write",
                content=f"Successfully created Notion page \"{title}\" (ID: {page_id}). URL: {page_url}",
                citations=citations,
            )

    except Exception as exc:
        logger.error("notion_create_page: unexpected error — %s", exc)
        return ContextPayload(
            intent="notion_write",
            content="[Notion page creation error — tell the user something went wrong]",
        )


async def notion_append_blocks(
    page_id: str,
    content: str,
    user_id: str,
    settings,
) -> ContextPayload:
    """Append paragraph blocks to an existing Notion page."""
    token_mgr = get_token_manager(settings)
    access_token = await token_mgr.get_valid_token(user_id, "notion")
    if not access_token:
        return _not_connected()

    # Build content blocks from text
    blocks = []
    for paragraph in content.split("\n"):
        paragraph = paragraph.strip()
        if paragraph:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": paragraph}}]
                },
            })

    if not blocks:
        return ContextPayload(
            intent="notion_write",
            content="[No content to append — tell the user to provide some text]",
        )

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            res = await client.patch(
                f"{_NOTION_API}/blocks/{page_id}/children",
                headers=_notion_headers(access_token),
                json={"children": blocks},
            )

            if res.status_code == 401:
                return _not_connected()

            if res.status_code != 200:
                error_body = res.text[:300]
                logger.warning("notion_append_blocks: API error %s — %s", res.status_code, error_body)
                return ContextPayload(
                    intent="notion_write",
                    content=f"[Failed to append to Notion page (HTTP {res.status_code}) — tell the user there was an error]",
                )

            return ContextPayload(
                intent="notion_write",
                content=f"Successfully appended content to Notion page (ID: {page_id}).",
            )

    except Exception as exc:
        logger.error("notion_append_blocks: unexpected error — %s", exc)
        return ContextPayload(
            intent="notion_write",
            content="[Notion append error — tell the user something went wrong]",
        )
