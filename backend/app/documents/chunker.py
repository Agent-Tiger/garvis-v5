import re


def chunk_text(
    text: str,
    chunk_size: int = 800,
    overlap: int = 200,
) -> list[str]:
    """Split text into overlapping chunks.

    Strategy:
    1. Try to split on paragraph boundaries (double newline).
    2. Fall back to sentence boundaries within oversized paragraphs.
    3. Fall back to hard character splits as a last resort.

    Args:
        text: The input text to chunk.
        chunk_size: Maximum characters per chunk.
        overlap: Number of characters to overlap between consecutive chunks.

    Returns:
        A list of non-empty chunk strings.
    """
    text = text.strip()
    if not text:
        return []

    if len(text) <= chunk_size:
        return [text]

    # Step 1: Split on paragraph boundaries
    paragraphs = re.split(r"\n\s*\n", text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    # Step 2: If any paragraph exceeds chunk_size, split it further on sentence boundaries
    segments: list[str] = []
    for para in paragraphs:
        if len(para) <= chunk_size:
            segments.append(para)
        else:
            # Split on sentence boundaries: ". ", "? ", "! "
            sentences = re.split(r"(?<=[.?!])\s+", para)
            segments.extend(s.strip() for s in sentences if s.strip())

    # Step 3: Assemble segments into chunks with overlap
    chunks: list[str] = []
    current_chunk: list[str] = []
    current_len = 0

    for segment in segments:
        segment_len = len(segment)

        # If a single segment is longer than chunk_size, hard-split it
        if segment_len > chunk_size:
            # Flush the current chunk first
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_len = 0

            start = 0
            while start < segment_len:
                end = start + chunk_size
                chunk_slice = segment[start:end]
                if chunk_slice.strip():
                    chunks.append(chunk_slice.strip())
                start = end - overlap
            continue

        # Would adding this segment exceed chunk_size?
        separator_len = 1 if current_chunk else 0  # space between segments
        if current_len + separator_len + segment_len > chunk_size and current_chunk:
            # Emit the current chunk
            chunks.append(" ".join(current_chunk))

            # Start new chunk with overlap: carry forward enough text
            overlap_text = " ".join(current_chunk)[-overlap:] if overlap > 0 else ""
            if overlap_text:
                current_chunk = [overlap_text]
                current_len = len(overlap_text)
            else:
                current_chunk = []
                current_len = 0

        current_chunk.append(segment)
        current_len += separator_len + segment_len

    # Flush remaining content
    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return [c for c in chunks if c.strip()]
