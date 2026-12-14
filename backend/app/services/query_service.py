
from app.schemas.query import QueryRequest, QueryResponse


def process_query(request: QueryRequest) -> QueryResponse:

    return QueryResponse(
        question=request.question,
        answer="NEXUS has received your engineering question. AI retrieval is not implemented yet.",
        status="received"
    )
