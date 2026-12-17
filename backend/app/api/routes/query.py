
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.query import QueryRequest, QueryResponse
from app.services.query_service import process_query


router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def submit_query(
    request: QueryRequest,
    db: Session = Depends(get_db)
):
    return process_query(request, db)
