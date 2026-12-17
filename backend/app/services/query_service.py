
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.schemas.query import (
    QueryRequest,
    QueryResponse,
    RetrievedSource
)
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import get_embedding_service
from app.services.llm_service import generate_answer


RETRIEVAL_LIMIT = 20
FINAL_RESULT_LIMIT = 5
RRF_K = 60


def process_query(
    request: QueryRequest,
    db: Session
) -> QueryResponse:

    # 1. Generate an embedding for the user's question
    embedding_service = get_embedding_service()
    query_embedding = embedding_service.embed_query(request.question)

    # 2. Semantic search using pgvector
    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    semantic_statement = (
        select(DocumentChunk, Document.filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.embedding.is_not(None))
        .order_by(distance)
        .limit(RETRIEVAL_LIMIT)
    )

    semantic_results = db.execute(semantic_statement).all()

    # 3. Keyword search using PostgreSQL full-text search
    search_query = func.plainto_tsquery(
        "english",
        request.question
    )

    search_vector = func.to_tsvector(
        "english",
        DocumentChunk.content
    )

    keyword_rank = func.ts_rank_cd(
        search_vector,
        search_query
    )

    keyword_statement = (
        select(DocumentChunk, Document.filename)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(search_vector.op("@@")(search_query))
        .order_by(keyword_rank.desc())
        .limit(RETRIEVAL_LIMIT)
    )

    keyword_results = db.execute(keyword_statement).all()

    # 4. Combine both result lists using Reciprocal Rank Fusion
    combined_results = {}

    for rank, row in enumerate(semantic_results, start=1):
        chunk, filename = row

        combined_results[chunk.id] = {
            "chunk": chunk,
            "filename": filename,
            "score": 1 / (RRF_K + rank)
        }

    for rank, row in enumerate(keyword_results, start=1):
        chunk, filename = row

        if chunk.id in combined_results:
            combined_results[chunk.id]["score"] += (
                1 / (RRF_K + rank)
            )
        else:
            combined_results[chunk.id] = {
                "chunk": chunk,
                "filename": filename,
                "score": 1 / (RRF_K + rank)
            }

    # 5. Sort and select the highest-ranked chunks
    ranked_results = sorted(
        combined_results.values(),
        key=lambda item: item["score"],
        reverse=True
    )[:FINAL_RESULT_LIMIT]

    sources = [
        RetrievedSource(
            document_id=item["chunk"].document_id,
            filename=item["filename"],
            chunk_index=item["chunk"].chunk_index,
            page=item["chunk"].page,
            content=item["chunk"].content,
            retrieval_score=item["score"]
        )
        for item in ranked_results
    ]

    # 6. Return the retrieved evidence
    if sources:
      answer = generate_answer(
        request.question,
        sources
      )
      status = "answered"
    else:
        answer = "No relevant engineering knowledge was found."
        status = "no_results"

    return QueryResponse(
        question=request.question,
        answer=answer,
        status=status,
        sources=sources
    )
