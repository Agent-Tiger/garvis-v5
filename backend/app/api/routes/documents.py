import asyncio
import logging
import uuid

from fastapi import APIRouter, File, Header, HTTPException, UploadFile

from app.config.settings import settings
from app.documents.chunker import chunk_text
from app.documents.embedder import embed_text
from app.documents.parser import parse_document
from app.documents.store import store_document, list_user_documents
from app.services.usage import check_doc_limit, increment_doc_count

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/documents/list")
async def list_documents(x_user_id: str = Header(default="anonymous")):
    """List all documents uploaded by this user."""
    docs = await list_user_documents(
        user_id=x_user_id,
        qdrant_url=settings.QDRANT_URL,
        qdrant_key=settings.QDRANT_API_KEY,
    )
    return {"documents": docs}


@router.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    x_user_id: str = Header(default="anonymous"),
):
    """Upload and index a document for RAG retrieval.

    Parses the document, chunks it, embeds all chunks concurrently,
    and stores them in Qdrant. Requires OPENAI_API_KEY and QDRANT_URL.

    Headers:
        x-user-id: User identifier for scoping documents (default: "anonymous").

    Returns:
        {"doc_id": str, "chunks": int, "filename": str}
    """
    # Guard: check document quota before doing any work
    allowed, reason = await check_doc_limit(x_user_id, settings.SUPABASE_URL, settings.SUPABASE_KEY)
    if not allowed:
        raise HTTPException(status_code=429, detail=reason)

    # Guard: require both keys before doing any work
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=422,
            detail="OPENAI_API_KEY is not configured. Document upload is unavailable.",
        )
    if not settings.QDRANT_URL:
        raise HTTPException(
            status_code=422,
            detail="QDRANT_URL is not configured. Document upload is unavailable.",
        )

    filename = file.filename or "unknown"
    doc_id = str(uuid.uuid4())

    logger.info(
        "documents/upload: user_id=%s filename=%s doc_id=%s", x_user_id, filename, doc_id
    )

    # 1. Read raw bytes
    try:
        file_bytes = await file.read()
    except Exception as exc:
        logger.error("documents/upload: file read failed — %s", exc)
        raise HTTPException(status_code=400, detail=f"Could not read uploaded file: {exc}")

    # C-4: File size limit
    if len(file_bytes) > 20 * 1024 * 1024:
        return {"error": "file_too_large", "message": "File must be under 20 MB"}

    # M-4: Log unknown file types by magic bytes (conservative — don't reject yet)
    _ALLOWED_MAGIC = {
        b"%PDF": "pdf",
        b"PK\x03\x04": "docx",
        b"PK\x05\x06": "docx",
    }
    is_known_type = any(file_bytes[:len(m)] == m for m in _ALLOWED_MAGIC)
    content_type_header = file.content_type or ""
    if not is_known_type and "text" not in content_type_header:
        logger.warning(
            "documents/upload: unknown file type — content_type=%s size=%d filename=%s",
            content_type_header,
            len(file_bytes),
            filename,
        )

    # 2. Parse text from document
    try:
        text = await parse_document(file_bytes, filename)
    except Exception as exc:
        logger.error("documents/upload: parse failed for %s — %s", filename, exc)
        raise HTTPException(
            status_code=422, detail=f"Could not parse document '{filename}': {exc}"
        )

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail=f"Document '{filename}' contains no extractable text.",
        )

    # 3. Chunk text
    chunks = chunk_text(text)
    if not chunks:
        raise HTTPException(
            status_code=422,
            detail=f"Document '{filename}' produced no text chunks.",
        )

    logger.info("documents/upload: %d chunks from '%s'", len(chunks), filename)

    # 4. Embed all chunks concurrently
    try:
        embeddings: list[list[float]] = await asyncio.gather(
            *[embed_text(chunk, settings.OPENAI_API_KEY) for chunk in chunks]
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.error("documents/upload: embedding failed — %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Embedding service error: {exc}",
        )

    # 5. Store in Qdrant
    try:
        await store_document(
            user_id=x_user_id,
            doc_id=doc_id,
            filename=filename,
            chunks=chunks,
            embeddings=embeddings,
            qdrant_url=settings.QDRANT_URL,
            qdrant_key=settings.QDRANT_API_KEY,
        )
    except Exception as exc:
        logger.error("documents/upload: store failed — %s", exc)
        raise HTTPException(
            status_code=502,
            detail=f"Vector store error: {exc}",
        )

    asyncio.create_task(increment_doc_count(x_user_id, settings.SUPABASE_URL, settings.SUPABASE_KEY))

    return {"doc_id": doc_id, "chunks": len(chunks), "filename": filename}
