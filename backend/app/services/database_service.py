
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


def save_document_and_chunks(
    db: Session,
    document_data: dict,
    chunks: list[dict]
):
    try:
        # Create the parent document record
        document = Document(
            id=document_data["document_id"],
            filename=document_data["filename"],
            file_type=document_data["file_type"],
            size_bytes=document_data["size_bytes"]
        )

        # Add the document to the database session
        db.add(document)

        # Create and add all chunk records
        for chunk_data in chunks:

            chunk = DocumentChunk(
                id=chunk_data["chunk_id"],
                document_id=chunk_data["document_id"],
                chunk_index=chunk_data["chunk_index"],
                page=chunk_data["page"],
                content=chunk_data["content"],
                character_count=chunk_data["character_count"],
                embedding=chunk_data.get("embedding")
            )

            db.add(chunk)

        # Commit everything as one transaction
        db.commit()

        return document

    except Exception:
        db.rollback()
        raise
