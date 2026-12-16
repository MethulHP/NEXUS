
from fastapi import APIRouter, File, HTTPException, UploadFile, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db

from app.schemas.document import (
    DocumentUploadResponse,
    DocumentResponse,
    DocumentChunkResponse
)

from app.services.ingestion_service import (
    store_document,
    UnsupportedFileTypeError,
    FileTooLargeError,
    EmptyFileError
)

from app.services.document_service import (
    get_all_documents,
    get_document_by_id,
    get_document_chunks
)


router = APIRouter()


# --------------------------------------------------
# 1. Upload a document
# --------------------------------------------------

@router.post(
    "/documents/upload",
    response_model=DocumentUploadResponse
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        result = await store_document(file, db)
        return result

    except UnsupportedFileTypeError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileTooLargeError as error:
        raise HTTPException(
            status_code=413,
            detail=str(error)
        )

    except EmptyFileError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    finally:
        await file.close()


# --------------------------------------------------
# 2. Retrieve all uploaded documents
# --------------------------------------------------

@router.get(
    "/documents",
    response_model=list[DocumentResponse]
)
def list_documents(
    db: Session = Depends(get_db)
):
    return get_all_documents(db)


# --------------------------------------------------
# 3. Retrieve one document by ID
# --------------------------------------------------

@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse
)
def retrieve_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = get_document_by_id(db, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return {
        "id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "size_bytes": document.size_bytes,
        "created_at": document.created_at,
        "chunk_count": len(document.chunks)
    }


# --------------------------------------------------
# 4. Retrieve all chunks belonging to a document
# --------------------------------------------------

@router.get(
    "/documents/{document_id}/chunks",
    response_model=list[DocumentChunkResponse]
)
def retrieve_document_chunks(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = get_document_by_id(db, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return get_document_chunks(db, document_id)
