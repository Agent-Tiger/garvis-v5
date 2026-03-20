from qdrant_client import QdrantClient
from app.config.settings import settings

_client: QdrantClient | None = None


def get_qdrant() -> QdrantClient | None:
    global _client
    if _client is None and settings.QDRANT_URL:
        _client = QdrantClient(url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY)
    return _client
