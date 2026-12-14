
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.document import DocumentUploadResponse
from app.services.ingestion_service import (
    store_document,
    UnsupportedFileTypeError,
    FileTooLargeError,
    EmptyFileError,
)

router = APIRouter()


@router.post(
    "/documents/upload",
    response_model=DocumentUploadResponse
)
async def upload_document(file: UploadFile = File(...)):

    try:
        result = await store_document(file)
        return result

    except UnsupportedFileTypeError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except FileTooLargeError as error:
        raise HTTPException(status_code=413, detail=str(error))

    except EmptyFileError as error:
        raise HTTPException(status_code=400, detail=str(error))

    finally:
        await file.close()
