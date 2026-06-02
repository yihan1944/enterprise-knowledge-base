"""Text chunking — split pages into overlapping chunks."""

from app.config import get_settings

settings = get_settings()


def chunk_pages(
    pages: list[dict],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[dict]:
    """Split pages into chunks with overlap.

    Args:
        pages: list of {page_number, text}
        chunk_size: max characters per chunk
        chunk_overlap: overlap characters between chunks

    Returns:
        list of {content, metadata: {page_number, chunk_index}}
    """
    chunk_size = chunk_size or settings.chunk_size
    chunk_overlap = chunk_overlap or settings.chunk_overlap

    # Merge all pages into one text with page markers
    full_text = ""
    page_map = []  # (char_offset, page_number)
    for page in pages:
        page_map.append((len(full_text), page["page_number"]))
        full_text += page["text"] + "\n"

    # Split into chunks
    chunks = []
    start = 0
    chunk_index = 0

    while start < len(full_text):
        end = start + chunk_size

        # Find a good break point (sentence or paragraph boundary)
        if end < len(full_text):
            # Try to break at paragraph
            break_idx = full_text.rfind("\n", start + chunk_size // 2, end)
            if break_idx == -1:
                # Try to break at sentence
                for sep in ["。", "！", "？", ". ", "! ", "? "]:
                    break_idx = full_text.rfind(sep, start + chunk_size // 2, end)
                    if break_idx != -1:
                        break_idx += len(sep)
                        break
            if break_idx != -1 and break_idx > start:
                end = break_idx

        content = full_text[start:end].strip()
        if not content:
            start = end - chunk_overlap if end - chunk_overlap > start else end
            continue

        # Determine which page this chunk belongs to
        page_number = 1
        for offset, pn in page_map:
            if offset <= start:
                page_number = pn
            else:
                break

        chunks.append({
            "content": content,
            "metadata": {
                "page_number": page_number,
                "chunk_index": chunk_index,
            },
        })
        chunk_index += 1

        # Move start forward with overlap
        next_start = end - chunk_overlap
        if next_start <= start:
            next_start = end
        start = next_start

    return chunks
