import io
import logging

logger = logging.getLogger(__name__)


async def parse_document(file_bytes: bytes, filename: str) -> str:
    """Extract text from a document.

    Supports PDF (via unstructured) and plain text files.
    Falls back to raw UTF-8 decode if unstructured is not available.

    Args:
        file_bytes: Raw bytes of the uploaded file.
        filename: Original filename (used to determine file type).

    Returns:
        Extracted text as a single string.
    """
    import asyncio

    lower_name = filename.lower()

    # --- Plain text files: decode directly ---
    if lower_name.endswith((".txt", ".md", ".rst", ".csv")):
        try:
            return file_bytes.decode("utf-8", errors="replace")
        except Exception as exc:
            logger.warning("parser: text decode error for %s — %s", filename, exc)
            return ""

    # --- PDF files: use unstructured if available ---
    if lower_name.endswith(".pdf"):
        try:
            from unstructured.partition.pdf import partition_pdf  # type: ignore

            def _sync_parse_pdf() -> str:
                with io.BytesIO(file_bytes) as buf:
                    elements = partition_pdf(file=buf)
                return "\n\n".join(str(el) for el in elements if str(el).strip())

            return await asyncio.to_thread(_sync_parse_pdf)

        except ImportError:
            logger.warning(
                "parser: unstructured not installed — falling back to raw decode for %s",
                filename,
            )
            return file_bytes.decode("utf-8", errors="replace")
        except Exception as exc:
            logger.warning("parser: PDF parse error for %s — %s", filename, exc)
            # Attempt raw decode as last resort
            return file_bytes.decode("utf-8", errors="replace")

    # --- Other document types: try unstructured auto-detect ---
    try:
        from unstructured.partition.auto import partition  # type: ignore

        def _sync_parse_auto() -> str:
            with io.BytesIO(file_bytes) as buf:
                elements = partition(file=buf, metadata_filename=filename)
            return "\n\n".join(str(el) for el in elements if str(el).strip())

        return await asyncio.to_thread(_sync_parse_auto)

    except ImportError:
        logger.warning(
            "parser: unstructured not installed — falling back to raw decode for %s",
            filename,
        )
        return file_bytes.decode("utf-8", errors="replace")
    except Exception as exc:
        logger.warning("parser: auto-parse error for %s — %s", filename, exc)
        return file_bytes.decode("utf-8", errors="replace")
