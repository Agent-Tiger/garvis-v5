import asyncio
import logging
import uuid

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "garvis_documents"
_VECTOR_SIZE = 1536


async def store_document(
    user_id: str,
    doc_id: str,
    filename: str,
    chunks: list[str],
    embeddings: list[list[float]],
    qdrant_url: str,
    qdrant_key: str | None,
) -> None:
    """Store document chunks with their embeddings in Qdrant.

    Creates the 'garvis_documents' collection if it doesn't exist.
    Upserts all chunks as vector points with metadata payload.

    Args:
        user_id: Owner of the document.
        doc_id: Unique document identifier.
        filename: Original filename.
        chunks: List of text chunk strings.
        embeddings: Corresponding embedding vectors (must match len(chunks)).
        qdrant_url: Qdrant instance URL.
        qdrant_key: Optional Qdrant API key.
    """
    if not qdrant_url:
        logger.warning("store_document: QDRANT_URL is not configured, skipping store")
        return

    if len(chunks) != len(embeddings):
        raise ValueError(
            f"store_document: chunks ({len(chunks)}) and embeddings ({len(embeddings)}) "
            "must have the same length."
        )

    if not chunks:
        logger.info("store_document: no chunks to store for doc_id=%s", doc_id)
        return

    def _sync_store() -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.models import (
            Distance,
            VectorParams,
            PointStruct,
            PayloadSchemaType,
        )

        client = QdrantClient(url=qdrant_url, api_key=qdrant_key or "")

        # Create collection if it doesn't exist
        existing_collections = {c.name for c in client.get_collections().collections}
        if _COLLECTION_NAME not in existing_collections:
            client.create_collection(
                collection_name=_COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=_VECTOR_SIZE,
                    distance=Distance.COSINE,
                ),
            )
            client.create_payload_index(
                collection_name=_COLLECTION_NAME,
                field_name="user_id",
                field_schema=PayloadSchemaType.KEYWORD,
            )
            logger.info("store_document: created collection '%s' with user_id index", _COLLECTION_NAME)

        # Build points
        points: list[PointStruct] = []
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc_id}:{idx}"))
            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "user_id": user_id,
                        "doc_id": doc_id,
                        "filename": filename,
                        "text": chunk,
                        "chunk_index": idx,
                    },
                )
            )

        # Upsert in batches of 100
        batch_size = 100
        for start in range(0, len(points), batch_size):
            batch = points[start : start + batch_size]
            client.upsert(collection_name=_COLLECTION_NAME, points=batch)

        logger.info(
            "store_document: upserted %d chunks for doc_id=%s user_id=%s",
            len(chunks),
            doc_id,
            user_id,
        )

    try:
        await asyncio.to_thread(_sync_store)
    except ImportError:
        logger.error("store_document: qdrant-client is not installed")
        raise
    except Exception as exc:
        logger.error("store_document: failed to store doc_id=%s — %s", doc_id, exc)
        raise


async def list_user_documents(
    user_id: str,
    qdrant_url: str,
    qdrant_key: str | None,
) -> list[dict]:
    """Return a deduplicated list of documents uploaded by this user.

    Each dict has: doc_id, filename, chunks (count of points with that doc_id).
    Returns [] gracefully if Qdrant is not configured or fails.
    """
    if not qdrant_url:
        return []

    def _sync_list() -> list[dict]:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        client = QdrantClient(url=qdrant_url, api_key=qdrant_key or "")

        # Check collection exists
        existing_collections = {c.name for c in client.get_collections().collections}
        if _COLLECTION_NAME not in existing_collections:
            return []

        user_filter = Filter(
            must=[
                FieldCondition(
                    key="user_id",
                    match=MatchValue(value=user_id),
                )
            ]
        )

        # Scroll through all points for this user
        all_points = []
        offset = None
        while True:
            results, next_offset = client.scroll(
                collection_name=_COLLECTION_NAME,
                scroll_filter=user_filter,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            all_points.extend(results)
            if next_offset is None:
                break
            offset = next_offset

        # Deduplicate by doc_id
        docs: dict[str, dict] = {}
        for point in all_points:
            payload = point.payload or {}
            doc_id = payload.get("doc_id", "")
            filename = payload.get("filename", "unknown")
            if not doc_id:
                continue
            if doc_id not in docs:
                docs[doc_id] = {"doc_id": doc_id, "filename": filename, "chunks": 0}
            docs[doc_id]["chunks"] += 1

        return list(docs.values())

    try:
        return await asyncio.to_thread(_sync_list)
    except ImportError:
        logger.error("list_user_documents: qdrant-client is not installed")
        return []
    except Exception as exc:
        logger.warning("list_user_documents: failed for user_id=%s — %s", user_id, exc)
        return []
