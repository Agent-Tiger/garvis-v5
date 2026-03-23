import logging
import uuid
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_OPENAI_EMBEDDINGS_URL = "https://api.openai.com/v1/embeddings"
_EMBEDDING_MODEL = "text-embedding-3-small"


async def _embed(text: str, api_key: str) -> list[float] | None:
    """Embed text via OpenAI REST API. Returns None on failure."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                _OPENAI_EMBEDDINGS_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={"model": _EMBEDDING_MODEL, "input": text},
            )
            response.raise_for_status()
            data = response.json()
            return data["data"][0]["embedding"]
    except Exception as exc:
        logger.warning("LongTermMemory._embed: failed — %s", exc)
        return None


class LongTermMemory:
    """Supabase-backed long-term memory using pgvector for semantic recall.

    Stores facts about the user as embeddings and retrieves them by
    cosine similarity. All methods silently no-op if credentials are missing.
    """

    def __init__(
        self,
        user_id: str,
        openai_key: str | None,
        supabase_url: str | None,
        supabase_key: str | None,
    ):
        self.user_id = user_id
        self._openai_key = openai_key
        self._supabase_url = supabase_url
        self._supabase_key = supabase_key
        self._enabled = bool(openai_key and supabase_url and supabase_key)

    def _is_ready(self) -> bool:
        return self._enabled

    async def _get_client(self):
        """Return an async Supabase client, or None if unavailable."""
        if not self._is_ready():
            return None
        try:
            from supabase import acreate_client  # type: ignore

            return await acreate_client(self._supabase_url, self._supabase_key)
        except ImportError:
            logger.warning("LongTermMemory: supabase SDK not installed")
            return None
        except Exception as exc:
            logger.warning("LongTermMemory: Supabase client error — %s", exc)
            return None

    async def store_memory(self, text: str, metadata: dict[str, Any] | None = None) -> None:
        """Embed and upsert a memory fact to Supabase user_memories table."""
        if not self._is_ready() or not text.strip():
            return

        embedding = await _embed(text, self._openai_key)
        if embedding is None:
            return

        client = await self._get_client()
        if client is None:
            return

        try:
            row = {
                "id": str(uuid.uuid4()),
                "user_id": self.user_id,
                "content": text,
                "embedding": embedding,
                "metadata": metadata or {},
            }
            await client.table("user_memories").upsert(row).execute()
            logger.info(
                "LongTermMemory.store_memory: stored fact for user_id=%s", self.user_id
            )
        except Exception as exc:
            logger.warning("LongTermMemory.store_memory: upsert failed — %s", exc)

    async def recall(self, query: str, limit: int = 5, min_similarity: float = 0.75) -> list[str]:
        """Recall memories semantically similar to the query.

        Uses pgvector cosine distance via a raw SQL RPC call.
        Filters out results with similarity below min_similarity.
        Returns a list of content strings.
        """
        if not self._is_ready() or not query.strip():
            return []

        embedding = await _embed(query, self._openai_key)
        if embedding is None:
            return []

        client = await self._get_client()
        if client is None:
            return []

        try:
            # Use Supabase RPC for pgvector similarity search
            # Expects a stored procedure: match_user_memories(query_embedding, user_id, match_count)
            # Fallback: raw select with order by embedding <=> vector
            response = await (
                client.rpc(
                    "match_user_memories",
                    {
                        "query_embedding": embedding,
                        "p_user_id": self.user_id,
                        "match_count": limit,
                    },
                ).execute()
            )
            rows = response.data or []
            # Filter by minimum similarity threshold
            filtered = [
                r["content"]
                for r in rows
                if r.get("content") and r.get("similarity", 0) >= min_similarity
            ]
            return filtered
        except Exception:
            # Fallback: table query — note ORDER BY vector <=> is not natively supported
            # without pgvector extension enabled; this is best-effort
            # No similarity scores available here, so return as-is without filtering
            try:
                response = await (
                    client.table("user_memories")
                    .select("content")
                    .eq("user_id", self.user_id)
                    .order("created_at", desc=True)
                    .limit(limit)
                    .execute()
                )
                rows = response.data or []
                return [r["content"] for r in rows if r.get("content")]
            except Exception as exc:
                logger.warning("LongTermMemory.recall: query failed — %s", exc)
                return []

    async def recall_recent(self, limit: int = 3) -> list[str]:
        """Recall the most recently stored memories regardless of query similarity.

        Useful for proactive surfacing — recent facts are likely relevant.
        """
        if not self._is_ready():
            return []

        client = await self._get_client()
        if client is None:
            return []

        try:
            response = await (
                client.table("user_memories")
                .select("content")
                .eq("user_id", self.user_id)
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            rows = response.data or []
            return [r["content"] for r in rows if r.get("content")]
        except Exception as exc:
            logger.warning("LongTermMemory.recall_recent: failed — %s", exc)
            return []

    async def get_context_string(self, query: str) -> str:
        """Return a formatted context string from recalled memories.

        Combines semantic recall (query-based) with recent memories
        for proactive surfacing. Returns empty string if nothing found.
        """
        import asyncio
        semantic, recent = await asyncio.gather(
            self.recall(query),
            self.recall_recent(limit=3),
        )

        # Deduplicate: recent memories that aren't already in semantic results
        semantic_set = set(semantic)
        proactive = [m for m in recent if m not in semantic_set]

        if not semantic and not proactive:
            return ""

        lines = []
        if semantic:
            lines.append("Background context about this user — use naturally when relevant, don't recite:")
            for memory in semantic:
                lines.append(f"- {memory}")

        if proactive:
            lines.append("")
            lines.append(
                "Recent facts you may weave in naturally if they add value "
                "(don't force them — only mention if genuinely relevant to what the user said):"
            )
            for memory in proactive:
                lines.append(f"- {memory}")

        return "\n".join(lines)
