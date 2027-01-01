
import json

from sqlalchemy import select

from app.db.database import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.graph_extraction_service import extract_and_store_chunk


def main():
    # 1. Retrieve one chunk from the SE3090 DevOps document.
    with SessionLocal() as db:
        statement = (
            select(DocumentChunk, Document.filename)
            .join(
                Document,
                DocumentChunk.document_id == Document.id
            )
            .where(
                Document.filename.ilike("%DevOps%"),
                DocumentChunk.content != ""
            )
           .order_by(DocumentChunk.character_count.desc())
           .limit(1)
        )

        row = db.execute(statement).first()

        if row is None:
            raise RuntimeError(
                "No suitable DevOps document chunk was found."
            )

        chunk, filename = row

        # Copy the data before closing the database session.
        chunk_data = {
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": filename,
            "content": chunk.content,
            "page": chunk.page,
        }

    print(f"Selected document: {chunk_data['filename']}")
    print(f"Selected chunk: {chunk_data['chunk_id']}")
    print("Sending chunk to Cloudflare Workers AI for extraction...")

    print("\n--- CHUNK CONTENT ---")
    print(chunk_data["content"])
    print("---------------------\n")

    # 2. Extract entities and relationships and store them in Neo4j.
    result = extract_and_store_chunk(**chunk_data)

    print("\nGraph extraction completed:")
    print(json.dumps(result, indent=4))


if __name__ == "__main__":
    main()
