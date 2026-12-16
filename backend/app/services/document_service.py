
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


def get_all_documents(db: Session):
    statement = (
        select(
            Document,
            func.count(DocumentChunk.id).label("chunk_count")
        )
        .outerjoin(
            DocumentChunk,
            Document.id == DocumentChunk.document_id
        )
        .group_by(Document.id)
        .order_by(Document.created_at.desc())
    )

    results = db.execute(statement).all()

    documents = []

    for document, chunk_count in results:
        documents.append({
            "id": document.id,
            "filename": document.filename,
            "file_type": document.file_type,
            "size_bytes": document.size_bytes,
            "created_at": document.created_at,
            "chunk_count": chunk_count
        })

    return documents


def get_document_by_id(db: Session, document_id: str):
    statement = select(Document).where(
        Document.id == document_id
    )

    return db.scalar(statement)


def get_document_chunks(db: Session, document_id: str):
    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )

    return list(db.scalars(statement).all())
