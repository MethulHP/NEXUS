
from sqlalchemy.orm import Session
from langsmith import traceable

from app.schemas.query import (
    QueryRequest,
    QueryResponse,
    RetrievedSource
)

from app.services.embedding_service import get_embedding_service
from app.services.retrieval_service import (
    semantic_search,
    keyword_search,
    reciprocal_rank_fusion
)
from app.services.reranking_service import get_reranking_service
from app.services.llm_service import generate_answer


FINAL_RESULT_LIMIT = 5


def _process_query_inputs(inputs: dict) -> dict:
    request = inputs.get("request")

    return {
        "question": request.question if request else ""
    }


@traceable(
    name="NEXUS Query",
    run_type="chain",
    process_inputs=_process_query_inputs
)
def process_query(
    request: QueryRequest,
    db: Session
) -> QueryResponse:

    # 1. Generate the question embedding
    embedding_service = get_embedding_service()

    query_embedding = embedding_service.embed_query(
        request.question
    )

    # 2. Run semantic retrieval
    semantic_results = semantic_search(
        db,
        request.question,
        query_embedding
    )

    # 3. Run keyword retrieval
    keyword_results = keyword_search(
        db,
        request.question
    )

    # 4. Combine rankings using RRF
    candidate_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results
    )

    # 5. Rerank candidates using the Cross-Encoder
    reranking_service = get_reranking_service()

    candidate_texts = [
        item["content"]
        for item in candidate_results
    ]

    reranking_scores = reranking_service.rerank(
        request.question,
        candidate_texts
    )

    for item, score in zip(candidate_results, reranking_scores):
        item["reranking_score"] = float(score)

    ranked_results = sorted(
        candidate_results,
        key=lambda item: item["reranking_score"],
        reverse=True
    )[:FINAL_RESULT_LIMIT]

    # 6. Prepare source references
    sources = [
        RetrievedSource(
            document_id=item["document_id"],
            filename=item["filename"],
            chunk_index=item["chunk_index"],
            page=item["page"],
            content=item["content"],
            retrieval_score=item["reranking_score"]
        )
        for item in ranked_results
    ]

    # 7. Generate an answer using Gemini
    if sources:

        answer = generate_answer(
            request.question,
            sources
        )

        status = "answered"

    else:

        answer = "No relevant engineering knowledge was found."
        status = "no_results"

    # 8. Return the final response
    return QueryResponse(
        question=request.question,
        answer=answer,
        status=status,
        sources=sources
    )
