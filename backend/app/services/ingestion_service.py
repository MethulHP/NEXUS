
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from neo4j.exceptions import AuthError, ConfigurationError, Neo4jError, ServiceUnavailable, SessionExpired
from sqlalchemy.orm import Session

from app.db.neo4j import verify_neo4j_connection
from app.services.chunking_service import create_document_chunks
from app.services.database_service import save_document_and_chunks
from app.services.embedding_service import get_embedding_service
from app.services.extraction_service import extract_document
from app.services.graph_extraction_service import (
    extract_and_store_chunk,
    is_chunk_worth_extracting,
)


logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}
MAX_FILE_SIZE = 10 * 1024 * 1024

STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"

NEO4J_CONNECTION_ERRORS = (
    ServiceUnavailable,
    SessionExpired,
    AuthError,
    ConfigurationError,
)


class UnsupportedFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


class EmptyFileError(Exception):
    pass


def _safe_error_message(error: Exception) -> str:
    """Format an error summary without exposing secrets or stack traces."""
    return f"{error.__class__.__name__}: {error}"


def _run_graph_extraction(
    document_id: str,
    original_filename: str,
    document_chunks: list[dict],
) -> dict:
    """
    Run automatic knowledge graph extraction for all chunks of a saved document.
    Preserves PostgreSQL data regardless of Neo4j or LLM failures and reports
    accurate per-status counts and failed chunk IDs for later retry.
    """
    # Pre-flight check: avoid burning Cloudflare API calls if Neo4j is unreachable.
    try:
        verify_neo4j_connection()
    except (*NEO4J_CONNECTION_ERRORS, ValueError, OSError) as error:
        error_summary = _safe_error_message(error)
        logger.error(
            "Neo4j unavailable before graph extraction for %s: %s",
            original_filename,
            error_summary,
        )
        return {
            "status": "neo4j_unavailable",
            "chunks_processed": 0,
            "chunks_succeeded": 0,
            "chunks_empty": 0,
            "chunks_skipped": 0,
            "chunks_failed": len(document_chunks),
            "entities_extracted": 0,
            "relationships_extracted": 0,
            "relationships_skipped": 0,
            "failed_chunk_ids": [chunk["chunk_id"] for chunk in document_chunks],
            "error": error_summary,
        }

    chunks_succeeded = 0
    chunks_empty = 0
    chunks_skipped = 0
    entities_extracted = 0
    relationships_extracted = 0
    relationships_skipped = 0
    failed_chunk_ids: list[str] = []
    neo4j_error: str | None = None
    last_error: str | None = None

    logger.info(
        "Starting automatic graph extraction for document: %s (%s chunks)",
        original_filename,
        len(document_chunks),
    )

    for index, chunk in enumerate(document_chunks, start=1):
        chunk_id = chunk["chunk_id"]
        content = chunk["content"]
        page = chunk.get("page")

        if not is_chunk_worth_extracting(content):
            chunks_skipped += 1
            logger.info(
                "Skipping empty or trivial chunk %s/%s (%s) for graph extraction.",
                index,
                len(document_chunks),
                chunk_id,
            )
            continue

        logger.info(
            "Processing graph extraction for chunk %s/%s: %s",
            index,
            len(document_chunks),
            chunk_id,
        )

        try:
            result = extract_and_store_chunk(
                chunk_id=chunk_id,
                document_id=document_id,
                filename=original_filename,
                content=content,
                page=page,
            )

            chunks_succeeded += 1
            if result.get("status") == "empty":
                chunks_empty += 1

            entities_extracted += result["entities_extracted"]
            relationships_extracted += result["relationships_extracted"]
            relationships_skipped += result.get("relationships_skipped", 0)

            logger.info(
                "Graph extraction completed for chunk %s (status=%s). "
                "Entities: %s, Relationships: %s (skipped: %s).",
                chunk_id,
                result.get("status"),
                result["entities_extracted"],
                result["relationships_extracted"],
                result.get("relationships_skipped", 0),
            )

        except NEO4J_CONNECTION_ERRORS as error:
            # Stop immediately so remaining chunks do not waste LLM calls.
            neo4j_error = _safe_error_message(error)
            remaining_ids = [
                c["chunk_id"]
                for c in document_chunks[index - 1:]
            ]
            failed_chunk_ids.extend(remaining_ids)
            logger.error(
                "Neo4j connection lost during graph extraction for chunk %s: %s. "
                "Marking %s remaining chunk(s) as failed.",
                chunk_id,
                neo4j_error,
                len(remaining_ids),
            )
            break

        except (Neo4jError, Exception) as error:
            # Graph extraction failure must not undo
            # the successful PostgreSQL document upload.
            last_error = _safe_error_message(error)
            failed_chunk_ids.append(chunk_id)
            logger.exception(
                "Graph extraction failed for chunk %s. "
                "Continuing with the remaining chunks.",
                chunk_id,
            )

    chunks_failed = len(failed_chunk_ids)

    if neo4j_error is not None:
        status = "neo4j_unavailable"
        error_out = neo4j_error
    elif chunks_failed > 0 and chunks_succeeded > 0:
        status = "partial_failure"
        error_out = last_error
    elif chunks_failed > 0 and chunks_succeeded == 0:
        status = "failed"
        error_out = last_error
    elif chunks_succeeded == 0 and chunks_skipped > 0:
        status = "skipped"
        error_out = None
    elif entities_extracted == 0 and relationships_extracted == 0:
        status = "completed_empty"
        error_out = None
    else:
        status = "completed"
        error_out = None

    logger.info(
        "Graph extraction finished for %s (status=%s). "
        "Succeeded: %s (empty: %s), Skipped: %s, Failed: %s. "
        "Entities: %s. Relationships: %s (skipped: %s).",
        original_filename,
        status,
        chunks_succeeded,
        chunks_empty,
        chunks_skipped,
        chunks_failed,
        entities_extracted,
        relationships_extracted,
        relationships_skipped,
    )

    return {
        "status": status,
        "chunks_processed": chunks_succeeded,
        "chunks_succeeded": chunks_succeeded,
        "chunks_empty": chunks_empty,
        "chunks_skipped": chunks_skipped,
        "chunks_failed": chunks_failed,
        "entities_extracted": entities_extracted,
        "relationships_extracted": relationships_extracted,
        "relationships_skipped": relationships_skipped,
        "failed_chunk_ids": failed_chunk_ids,
        "error": error_out,
    }


async def store_document(file: UploadFile, db: Session) -> dict:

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
    saved_to_db = False

    try:

        # Step 1: Save the uploaded file.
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

        # Step 2: Extract text into LangChain Documents.
        extracted_documents = extract_document(
            destination,
            document_id,
            original_filename
        )

        if not extracted_documents:
            raise ValueError(
                "No readable text could be extracted from the document."
            )

        # Step 3: Calculate extracted characters.
        characters_extracted = sum(
            len(document.page_content)
            for document in extracted_documents
        )

        # Step 4: Split documents into chunks.
        document_chunks = create_document_chunks(
            extracted_documents
        )

        if not document_chunks:
            raise ValueError(
                "No document chunks were created."
            )

        # Step 5: Generate embeddings.
        embedding_service = get_embedding_service()

        chunk_texts = [
            chunk["content"]
            for chunk in document_chunks
        ]

        embeddings = embedding_service.embed_documents(chunk_texts)

        if len(embeddings) != len(document_chunks):
            raise ValueError(
                "The number of generated embeddings does not match "
                "the number of document chunks."
            )

        for chunk, embedding in zip(document_chunks, embeddings):
            chunk["embedding"] = embedding

        # Step 6: Prepare document information for PostgreSQL.
        document_data = {
            "document_id": document_id,
            "filename": original_filename,
            "file_type": extension,
            "size_bytes": total_size
        }

        # Step 7: Save document and chunks into PostgreSQL.
        save_document_and_chunks(
            db,
            document_data,
            document_chunks
        )
        saved_to_db = True

        logger.info(
            "Document %s and %s chunks saved to PostgreSQL.",
            original_filename,
            len(document_chunks),
        )

        # Step 8: Automatically extract and store graph knowledge.
        graph_extraction = _run_graph_extraction(
            document_id=document_id,
            original_filename=original_filename,
            document_chunks=document_chunks,
        )

        # Step 9: Return upload results.
        return {
            "document_id": document_id,
            "filename": original_filename,
            "file_type": extension,
            "size_bytes": total_size,
            "status": "uploaded",
            "extracted_sections": len(extracted_documents),
            "characters_extracted": characters_extracted,
            "chunk_count": len(document_chunks),
            "graph_extraction": graph_extraction,
        }

    except Exception:
        # Only remove the stored file if it was never persisted to PostgreSQL.
        if not saved_to_db:
            destination.unlink(missing_ok=True)
        raise
