import logging
from typing import Any

import httpx

from app.tools.normalizer import Citation, ContextPayload

logger = logging.getLogger(__name__)

_OPENAI_EMBEDDINGS_URL = "https://api.openai.com/v1/embeddings"
_EMBEDDING_MODEL = "text-embedding-3-small"
_COLLECTION_NAME = "garvis_documents"


async def _embed_query(query: str, api_key: str) -> list[float] | None:
    """Embed a query string via OpenAI REST API. Returns the vector or None on failure."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                _OPENAI_EMBEDDINGS_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": _EMBEDDING_MODEL, "input": query},
            )
            response.raise_for_status()
            data = response.json()
            return data["data"][0]["embedding"]
    except Exception as exc:
        logger.warning("document_qa: embedding failed — %s", exc)
        return None


async def document_qa(
    query: str,
    user_id: str,
    openai_key: str | None,
    qdrant_url: str | None,
    qdrant_key: str | None,
) -> ContextPayload:
    """Retrieve relevant document chunks from Qdrant for the given query.

    Returns a ContextPayload with formatted content and citations.
    Falls back to an empty payload when keys are missing or any step fails.
    """
    empty = ContextPayload(intent="document_qa", content="")

    if not openai_key or not qdrant_url or not query.strip():
        return empty

    # Embed the query
    embedding = await _embed_query(query, openai_key)
    if embedding is None:
        return empty

    # Search Qdrant
    try:
        import asyncio

        from qdrant_client import QdrantClient
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        def _sync_search() -> list[Any]:
            client = QdrantClient(url=qdrant_url, api_key=qdrant_key or "")
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="user_id",
                        match=MatchValue(value=user_id),
                    )
                ]
            )
            result = client.query_points(
                collection_name=_COLLECTION_NAME,
                query=embedding,
                limit=5,
                query_filter=query_filter,
                with_payload=True,
            )
            return result.points

        hits = await asyncio.to_thread(_sync_search)

        if not hits:
            return empty

        # Format results
        lines = ["Here is relevant information from your documents:\n"]
        citations: list[Citation] = []

        for hit in hits:
            payload = hit.payload or {}
            text = payload.get("text", "").strip()
            filename = payload.get("filename", "unknown document")
            chunk_index = payload.get("chunk_index", 0)

            if text:
                lines.append(f"[From: {filename}]")
                lines.append(text)
                lines.append("")

                citations.append(
                    Citation(
                        url=f"doc://{payload.get('doc_id', '')}#chunk{chunk_index}",
                        title=filename,
                        snippet=text[:200],
                    )
                )

        content = "\n".join(lines).strip()
        return ContextPayload(intent="document_qa", content=content, citations=citations)

    except ImportError:
        logger.warning("document_qa: qdrant-client not installed")
        return empty
    except Exception as exc:
        logger.warning("document_qa: search failed — %s", exc)
        return empty
