import asyncio
import logging
from typing import Any

from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)


async def _tavily_search(query: str, api_key: str) -> list[dict[str, Any]]:
    """Run a single Tavily search query. Returns a list of result dicts."""
    try:
        from tavily import TavilyClient  # type: ignore

        def _sync_search() -> list[dict[str, Any]]:
            client = TavilyClient(api_key=api_key)
            response = client.search(query, max_results=3)
            return response.get("results", [])

        results = await asyncio.to_thread(_sync_search)
        normalized: list[dict[str, Any]] = []
        for r in results:
            normalized.append(
                {
                    "url": r.get("url", ""),
                    "title": r.get("title", ""),
                    "snippet": r.get("content", ""),
                    "score": r.get("score", 0.0),
                    "source": "tavily",
                }
            )
        return normalized
    except ImportError:
        logger.warning("web_search: tavily-python not installed")
        return []
    except Exception as exc:
        logger.warning("web_search: Tavily error for query '%s' — %s", query, exc)
        return []


async def _exa_search(query: str, api_key: str) -> list[dict[str, Any]]:
    """Run a single Exa search query. Returns a list of result dicts."""
    try:
        from exa_py import Exa  # type: ignore

        def _sync_search() -> list[dict[str, Any]]:
            client = Exa(api_key=api_key)
            response = client.search_and_contents(query, num_results=3, text=True)
            return response.results  # type: ignore[attr-defined]

        results = await asyncio.to_thread(_sync_search)
        normalized: list[dict[str, Any]] = []
        for r in results:
            snippet = ""
            if hasattr(r, "text") and r.text:
                snippet = r.text[:500]
            normalized.append(
                {
                    "url": getattr(r, "url", ""),
                    "title": getattr(r, "title", "") or "",
                    "snippet": snippet,
                    "score": getattr(r, "score", 0.0) or 0.0,
                    "source": "exa",
                }
            )
        return normalized
    except ImportError:
        logger.warning("web_search: exa-py not installed")
        return []
    except Exception as exc:
        logger.warning("web_search: Exa error for query '%s' — %s", query, exc)
        return []


def _deduplicate_and_rank(
    results: list[dict[str, Any]], top_n: int = 5
) -> list[dict[str, Any]]:
    """Deduplicate by URL and return top_n results by score."""
    seen_urls: set[str] = set()
    unique: list[dict[str, Any]] = []
    for r in results:
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique.append(r)
    # Sort descending by score
    unique.sort(key=lambda x: x.get("score", 0.0), reverse=True)
    return unique[:top_n]


def _format_results(results: list[dict[str, Any]]) -> str:
    """Format search results into a readable context string."""
    if not results:
        return ""
    lines = ["Here is current information from the web:\n"]
    for r in results:
        title = r.get("title", "").strip()
        snippet = r.get("snippet", "").strip()
        url = r.get("url", "").strip()
        if title:
            lines.append(title)
        if snippet:
            lines.append(snippet)
        if url:
            lines.append(url)
        lines.append("")  # blank line between results
    return "\n".join(lines).strip()


async def web_search(
    queries: list[str],
    tavily_key: str | None,
    exa_key: str | None,
) -> ContextPayload:
    """Search the web using Tavily and/or Exa in parallel.

    Returns a ContextPayload with formatted results and citations.
    Falls back to an empty payload on any unrecoverable error.
    """
    if not queries:
        return ContextPayload(intent="web_search", content="")

    # Filter to non-empty queries
    queries = [q.strip() for q in queries if q.strip()]
    if not queries:
        return ContextPayload(intent="web_search", content="")

    tasks: list[asyncio.Task] = []

    async def _collect_tavily() -> list[dict[str, Any]]:
        if not tavily_key:
            return []
        all_results: list[dict[str, Any]] = []
        sub_tasks = [_tavily_search(q, tavily_key) for q in queries]
        gathered = await asyncio.gather(*sub_tasks, return_exceptions=True)
        for g in gathered:
            if isinstance(g, list):
                all_results.extend(g)
        return all_results

    async def _collect_exa() -> list[dict[str, Any]]:
        if not exa_key:
            return []
        all_results: list[dict[str, Any]] = []
        sub_tasks = [_exa_search(q, exa_key) for q in queries]
        gathered = await asyncio.gather(*sub_tasks, return_exceptions=True)
        for g in gathered:
            if isinstance(g, list):
                all_results.extend(g)
        return all_results

    try:
        tavily_results, exa_results = await asyncio.gather(
            _collect_tavily(), _collect_exa()
        )
        all_results = tavily_results + exa_results
        top_results = _deduplicate_and_rank(all_results, top_n=5)

        if not top_results:
            return ContextPayload(intent="web_search", content="")

        content = _format_results(top_results)
        citations = [
            Citation(
                url=r.get("url", ""),
                title=r.get("title", ""),
                snippet=r.get("snippet", "")[:200],
            )
            for r in top_results
        ]
        return ContextPayload(intent="web_search", content=content, citations=citations)

    except Exception as exc:
        logger.error("web_search: fatal error — %s", exc)
        return ContextPayload(intent="web_search", content="")
