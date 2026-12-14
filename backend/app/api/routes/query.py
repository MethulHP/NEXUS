
from fastapi import APIRouter

from app.schemas.query import QueryRequest, QueryResponse
from app.services.query_service import process_query

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def submit_query(request: QueryRequest):

    response = process_query(request)

    return response
