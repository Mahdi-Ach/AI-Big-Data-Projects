
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.retrieval.hybrid_search_service import hybrid_search
from app.retrieval.reranker_service import reranker_service

RRF_K = 60


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    bank_id: uuid.UUID,
    top_k: int = 5,
    candidate_k: int = 20,
    as_of: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[tuple[Chunk, float]]:
    """Retrieve relevant chunks using hybrid search and RRF fusion."""

    if not query.strip() or top_k <= 0 or candidate_k <= 0:
        return []

    if (period_start is None) != (period_end is None):
        raise ValueError("Both period_start and period_end must be provided.")

    if period_start is not None and period_end is not None:
        if period_start > period_end:
            raise ValueError("period_start must not be after period_end.")

    hybrid_results = hybrid_search(
        db=db,
        query=query,
        bank_id=bank_id,
        top_k=candidate_k,
        candidate_k=candidate_k,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    if not hybrid_results:
        return []

    candidate_chunks = [chunk for chunk, _ in hybrid_results]

    # Rerank all candidates so both rankings can be fused.
    reranked_results = reranker_service.rerank(
        query=query,
        chunks=candidate_chunks,
        top_k=len(candidate_chunks),
    )

    chunks_by_id: dict[uuid.UUID, Chunk] = {}
    fused_scores: dict[uuid.UUID, float] = {}

    # Add the hybrid ranking.
    for rank, (chunk, _) in enumerate(hybrid_results, start=1):
        chunks_by_id[chunk.id] = chunk
        fused_scores[chunk.id] = 1.0 / (RRF_K + rank)

    # Add the reranker ranking.
    for rank, (chunk, _) in enumerate(reranked_results, start=1):
        chunks_by_id[chunk.id] = chunk
        fused_scores[chunk.id] = (
            fused_scores.get(chunk.id, 0.0)
            + 1.0 / (RRF_K + rank)
        )

    ranked_ids = sorted(
        fused_scores,
        key=fused_scores.__getitem__,
        reverse=True,
    )

    return [
        (chunks_by_id[chunk_id], fused_scores[chunk_id])
        for chunk_id in ranked_ids[:top_k]
    ]
