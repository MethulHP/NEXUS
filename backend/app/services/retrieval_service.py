
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from langsmith import traceable

from app.models.document import Document
from app.models.document_chunk import DocumentChunk


RETRIEVAL_LIMIT = 20
RRF_K = 60


def _process_retrieval_inputs(inputs: dict) -> dict:
    return {"question": inputs.get("question", "")}


@traceable(
    name="Semantic Retrieval",
    run_type="retriever",
    process_inputs=_process_retrieval_inputs
)
def semantic_search(
    db: Session,
    question: str,
    query_embedding: list[float]
) -> list[dict]:

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    statement = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.chunk_index,
            DocumentChunk.page,
            DocumentChunk.content,
            Document.filename,
            distance.label("distance")
        )
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.embedding.is_not(None))
        .order_by(distance)
        .limit(RETRIEVAL_LIMIT)
    )

    rows = db.execute(statement).all()

    return [
        {
            "id": row.id,
            "document_id": row.document_id,
            "chunk_index": row.chunk_index,
            "page": row.page,
            "content": row.content,
            "filename": row.filename,
            "search_score": float(row.distance)
        }
        for row in rows
    ]


@traceable(
    name="Keyword Retrieval",
    run_type="retriever",
    process_inputs=_process_retrieval_inputs
)
def keyword_search(
    db: Session,
    question: str
) -> list[dict]:

    search_query = func.plainto_tsquery(
        "english",
        question
    )

    search_vector = func.to_tsvector(
        "english",
        DocumentChunk.content
    )

    keyword_rank = func.ts_rank_cd(
        search_vector,
        search_query
    )

    statement = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.chunk_index,
            DocumentChunk.page,
            DocumentChunk.content,
            Document.filename,
            keyword_rank.label("keyword_score")
        )
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(search_vector.op("@@")(search_query))
        .order_by(keyword_rank.desc())
        .limit(RETRIEVAL_LIMIT)
    )

    rows = db.execute(statement).all()

    return [
        {
            "id": row.id,
            "document_id": row.document_id,
            "chunk_index": row.chunk_index,
            "page": row.page,
            "content": row.content,
            "filename": row.filename,
            "search_score": float(row.keyword_score)
        }
        for row in rows
    ]


@traceable(
    name="Reciprocal Rank Fusion",
    run_type="chain"
)
def reciprocal_rank_fusion(
    semantic_results: list[dict],
    keyword_results: list[dict]
) -> list[dict]:

    combined_results = {}

    for rank, result in enumerate(semantic_results, start=1):

        chunk_id = result["id"]

        combined_results[chunk_id] = {
            **result,
            "rrf_score": 1 / (RRF_K + rank)
        }

    for rank, result in enumerate(keyword_results, start=1):

        chunk_id = result["id"]

        if chunk_id in combined_results:

            combined_results[chunk_id]["rrf_score"] += (
                1 / (RRF_K + rank)
            )

        else:

            combined_results[chunk_id] = {
                **result,
                "rrf_score": 1 / (RRF_K + rank)
            }

    return sorted(
        combined_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )
