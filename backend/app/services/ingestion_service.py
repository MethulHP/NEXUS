
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from app.services.extraction_service import extract_document
from app.services.chunking_service import create_document_chunks


# Supported document formats
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

# Maximum upload size: 10 MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# Storage location: backend/data/documents/
STORAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "documents"


class UnsupportedFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


class EmptyFileError(Exception):
    pass


async def store_document(file: UploadFile) -> dict:
    original_filename = Path(file.filename or "").name
    extension = Path(original_filename).suffix.lower()

    # Validate the file extension
    if extension not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            "Only PDF, TXT and Markdown files are supported."
        )

    # Create the storage directory if it doesn't exist
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    # Generate a unique filename to avoid overwriting files
    document_id = str(uuid4())
    stored_filename = f"{document_id}{extension}"

    destination = STORAGE_DIR / stored_filename

    total_size = 0

    try:
        # Read and save the file in 1 MB chunks
        with destination.open("wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise FileTooLargeError(
                        "File size exceeds the 10 MB limit."
                    )

                buffer.write(chunk)

        # Reject empty files
        if total_size == 0:
            raise EmptyFileError("The uploaded file is empty.")

        extracted_pages = extract_document(destination)

        characters_extracted = sum(
           len(page["text"])
           for page in extracted_pages
)

        document_chunks = create_document_chunks(extracted_pages)

        chunk_count = len(document_chunks)

    except Exception:
        # Remove incomplete files if something goes wrong
        destination.unlink(missing_ok=True)
        raise

    return {
        "document_id": document_id,
        "filename": original_filename,
        "file_type": extension,
        "size_bytes": total_size,
        "status": "uploaded",
        "extracted_sections": len(extracted_pages),
        "characters_extracted": characters_extracted,
         "chunk_count": chunk_count,
    }
