
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session
from app.services.embedding_service import get_embedding_service
from app.services.extraction_service import extract_document
from app.services.chunking_service import create_document_chunks
from app.services.database_service import save_document_and_chunks


ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_FILE_SIZE = 10 * 1024 * 1024

STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"


class UnsupportedFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


class EmptyFileError(Exception):
    pass


async def store_document(file: UploadFile , db: Session) -> dict:

    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"Unsupported file type: {extension}"
        )

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    document_id = str(uuid4())

    stored_filename = f"{document_id}{extension}"
    destination = STORAGE_DIR / stored_filename

    total_size = 0

    try:

        with destination.open("wb") as buffer:

            while True:

                file_chunk = await file.read(1024 * 1024)

                if not file_chunk:
                    break

                total_size += len(file_chunk)

                if total_size > MAX_FILE_SIZE:
                    raise FileTooLargeError(
                        "File exceeds the 10 MB size limit."
                    )

                buffer.write(file_chunk)

        if total_size == 0:
            raise EmptyFileError("Uploaded file is empty.")

        # Step 1: Extract text into LangChain Documents
        extracted_documents = extract_document(
            destination,
            document_id,
            original_filename
        )

        if not extracted_documents:
            raise ValueError(
                "No readable text could be extracted from the document."
            )

        # Step 2: Calculate extracted characters
        characters_extracted = sum(
            len(document.page_content)
            for document in extracted_documents
        )

        # Step 3: Split documents into chunks
        document_chunks = create_document_chunks(
            extracted_documents
        )

         # Step 4: Generate embeddings for document chunks
        embedding_service = get_embedding_service()

        chunk_texts = [
            chunk["content"]
            for chunk in document_chunks
        ]

        embeddings = embedding_service.embed_documents(chunk_texts)

        for chunk, embedding in zip(document_chunks, embeddings):
            chunk["embedding"] = embedding

        # Prepare document information for PostgreSQL
        document_data = {
            "document_id": document_id,
            "filename": original_filename,
            "file_type": extension,
            "size_bytes": total_size
        }

        # Save document and chunks into PostgreSQL
        save_document_and_chunks(
            db,
            document_data,
            document_chunks
        )

       
        return {
            "document_id": document_id,
            "filename": original_filename,
            "file_type": extension,
            "size_bytes": total_size,
            "status": "uploaded",
            "extracted_sections": len(extracted_documents),
            "characters_extracted": characters_extracted,
            "chunk_count": len(document_chunks)
        }

    except Exception:
        destination.unlink(missing_ok=True)
        raise
