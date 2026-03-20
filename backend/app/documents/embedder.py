import logging

import httpx

logger = logging.getLogger(__name__)

_OPENAI_EMBEDDINGS_URL = "https://api.openai.com/v1/embeddings"
_EMBEDDING_MODEL = "text-embedding-3-small"


async def embed_text(text: str, api_key: str) -> list[float]:
    """Embed a text string using OpenAI text-embedding-3-small.

    Returns a list of 1536 floats.
    Raises ValueError if api_key is missing.
    Raises httpx.HTTPStatusError or RuntimeError on API failure.
    """
    if not api_key:
        raise ValueError("embed_text: OpenAI API key is required but not provided.")

    if not text.strip():
        raise ValueError("embed_text: input text must not be empty.")

    async with httpx.AsyncClient(timeout=30.0) as client:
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

    try:
        embedding: list[float] = data["data"][0]["embedding"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(
            f"embed_text: unexpected API response structure — {exc}"
        ) from exc

    return embedding
