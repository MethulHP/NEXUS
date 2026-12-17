
from functools import lru_cache

from sentence_transformers import CrossEncoder
from langsmith import traceable


MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"


@traceable(
    name="Cross-Encoder Reranking",
    run_type="chain"
)
def _rerank_documents(
    question: str,
    documents: list[str]
) -> list[float]:

    if not documents:
        return []

    reranking_service = get_reranking_service()

    pairs = [
        (question, document)
        for document in documents
    ]

    scores = reranking_service.model.predict(
        pairs,
        show_progress_bar=False
    )

    return scores.tolist()


class RerankingService:

    def __init__(self):
        self.model = CrossEncoder(
            MODEL_NAME,
            device="cpu"
        )

    def rerank(
        self,
        question: str,
        documents: list[str]
    ) -> list[float]:

        return _rerank_documents(question, documents)


@lru_cache(maxsize=1)
def get_reranking_service() -> RerankingService:
    return RerankingService()
