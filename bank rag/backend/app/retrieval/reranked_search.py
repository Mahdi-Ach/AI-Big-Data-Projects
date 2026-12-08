from datetime import datetime

from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import MODEL_NAME
from app.retrieval.hybrid_search import HybridSearchResult, search_hybrid_chunks
from app.retrieval.reranker import CrossEncoderReranker, RerankedSearchResult


def search_reranked_chunks(
    session: Session,
    query: str,
    query_embedding: list[float],
    *,
    reranker: CrossEncoderReranker,
    top_k: int = 5,
    candidate_k: int = 20,
    rrf_k: int = 60,
    embedding_model: str = MODEL_NAME,
    lexical_query: str | None = None,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
) -> list[RerankedSearchResult]:
    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if candidate_k < top_k:
        raise ValueError("candidate_k must be greater than or equal to top_k.")

    candidates: list[HybridSearchResult] = search_hybrid_chunks(
        session,
        query,
        query_embedding,
        top_k=candidate_k,
        candidate_k=candidate_k,
        rrf_k=rrf_k,
        embedding_model=embedding_model,
        lexical_query=lexical_query,
        bank_name=bank_name,
        category=category,
        language=language,
        effective_at=effective_at,
    )

    return reranker.rerank_chunks(
        query,
        candidates,
        top_k=top_k,
    )
