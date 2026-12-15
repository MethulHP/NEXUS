
from uuid import uuid4


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 150


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative and smaller than chunk size."
        )

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        # Prefer natural text boundaries instead of cutting
        # in the middle of a sentence or paragraph.
        if end < len(text):

            search_start = start + int(chunk_size * 0.7)

            paragraph_boundary = text.rfind(
                "\n\n", search_start, end
            )

            sentence_boundary = text.rfind(
                ". ", search_start, end
            )

            word_boundary = text.rfind(
                " ", search_start, end
            )

            boundary = max(
                paragraph_boundary,
                sentence_boundary,
                word_boundary,
            )

            if boundary > start:
                if boundary == paragraph_boundary:
                    end = boundary + 2
                elif boundary == sentence_boundary:
                    end = boundary + 1
                else:
                    end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        # Move backwards to preserve overlapping text.
        start = max(end - chunk_overlap, start + 1)

    return chunks


def create_document_chunks(
    extracted_pages: list[dict],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict]:

    document_chunks = []
    chunk_index = 0

    for page in extracted_pages:

        page_text = page["text"]
        page_number = page["page_number"]

        text_chunks = split_text(
            text=page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for chunk_text in text_chunks:

            document_chunks.append({
                "chunk_id": str(uuid4()),
                "chunk_index": chunk_index,
                "page_number": page_number,
                "text": chunk_text,
                "character_count": len(chunk_text),
            })

            chunk_index += 1

    return document_chunks
