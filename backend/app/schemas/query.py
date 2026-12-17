
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Engineering question submitted to NEXUS"
    )


class RetrievedSource(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    page: int | None
    content: str
    retrieval_score: float


class QueryResponse(BaseModel):
    question: str
    answer: str
    status: str
    sources: list[RetrievedSource] = Field(default_factory=list)
