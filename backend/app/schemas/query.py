
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="Engineering question submitted to NEXUS"
    )


class QueryResponse(BaseModel):
    question: str
    answer: str
    status: str
    