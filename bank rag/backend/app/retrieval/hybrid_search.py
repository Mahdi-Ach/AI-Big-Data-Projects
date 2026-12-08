from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import MODEL_NAME
from app.retrieval.lexical_search import (
    LexicalSearchResult,
    search_lexical_chunks,
)
from app.retrieval.vector_search import (
    VectorSearchResult,
    search_similar_chunks,
)


@dataclass(frozen=True)
class HybridSearchResult:
    chunk_id: UUID
    content: str
    chunk_index: int
    page_number: int | None
    document_id: UUID
    bank_name: str
    title: str
    category: str
    language: str
    source_url: str | None
    version_id: UUID
    version_number: int
    effective_from: datetime
    effective_until: datetime | None
    rrf_score: float
    vector_rank: int | None
    lexical_rank: int | None
    similarity_score: float | None
    lexical_score: float | None


@dataclass
class _FusionCandidate:
    metadata: VectorSearchResult | LexicalSearchResult
    rrf_score: float = 0.0
    vector_rank: int | None = None
    lexical_rank: int | None = None
    similarity_score: float | None = None
    lexical_score: float | None = None


def fuse_search_results(
    vector_results: list[VectorSearchResult],
    lexical_results: list[LexicalSearchResult],
    *,
    top_k: int = 5,
    rrf_k: int = 60,
) -> list[HybridSearchResult]:
    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if rrf_k <= 0:
        raise ValueError("rrf_k must be greater than zero.")

    candidates: dict[UUID, _FusionCandidate] = {}

    for rank, vector_result in enumerate(vector_results, start=1):
        candidate = candidates.setdefault(
            vector_result.chunk_id,
            _FusionCandidate(metadata=vector_result),
        )
        candidate.rrf_score += 1.0 / (rrf_k + rank)
        candidate.vector_rank = rank
        candidate.similarity_score = vector_result.similarity_score

    for rank, lexical_result in enumerate(lexical_results, start=1):
        candidate = candidates.setdefault(
            lexical_result.chunk_id,
            _FusionCandidate(metadata=lexical_result),
        )
        candidate.rrf_score += 1.0 / (rrf_k + rank)
        candidate.lexical_rank = rank
        candidate.lexical_score = lexical_result.rank_score

    ranked_candidates = sorted(
        candidates.values(),
        key=lambda candidate: (
            -candidate.rrf_score,
            candidate.metadata.chunk_id.hex,
        ),
    )

    results = []

    for candidate in ranked_candidates[:top_k]:
        metadata = candidate.metadata

        results.append(
            HybridSearchResult(
                chunk_id=metadata.chunk_id,
                content=metadata.content,
                chunk_index=metadata.chunk_index,
                page_number=metadata.page_number,
                document_id=metadata.document_id,
                bank_name=metadata.bank_name,
                title=metadata.title,
                category=metadata.category,
                language=metadata.language,
                source_url=metadata.source_url,
                version_id=metadata.version_id,
                version_number=metadata.version_number,
                effective_from=metadata.effective_from,
                effective_until=metadata.effective_until,
                rrf_score=candidate.rrf_score,
                vector_rank=candidate.vector_rank,
                lexical_rank=candidate.lexical_rank,
                similarity_score=candidate.similarity_score,
                lexical_score=candidate.lexical_score,
            )
        )

    return results


def search_hybrid_chunks(
    session: Session,
    query: str,
    query_embedding: list[float],
    *,
    top_k: int = 5,
    candidate_k: int = 20,
    rrf_k: int = 60,
    embedding_model: str = MODEL_NAME,
    lexical_query: str | None = None,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
) -> list[HybridSearchResult]:
    if candidate_k <= 0:
        raise ValueError("candidate_k must be greater than zero.")

    vector_results = search_similar_chunks(
        session,
        query_embedding,
        top_k=candidate_k,
        embedding_model=embedding_model,
        bank_name=bank_name,
        category=category,
        language=language,
        effective_at=effective_at,
    )

    lexical_results = search_lexical_chunks(
        session,
        lexical_query if lexical_query is not None else query,
        top_k=candidate_k,
        bank_name=bank_name,
        category=category,
        language=language,
        effective_at=effective_at,
    )

    return fuse_search_results(
        vector_results,
        lexical_results,
        top_k=top_k,
        rrf_k=rrf_k,
    )
