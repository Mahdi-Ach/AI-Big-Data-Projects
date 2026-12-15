import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.embeddings.embedding_service import embedding_service
from app.models.chunk import Chunk
from app.repositories.lexical_search_repository import search_chunks_lexically
from app.repositories.vector_search_repository import search_chunks_by_vector


def reciprocal_rank_fusion(
    ranked_lists: list[list[tuple[Chunk, float]]],
    k: int = 60,
) -> list[tuple[Chunk, float]]:
    """Fuse ranked result lists using Reciprocal Rank Fusion."""

    if k <= 0:
        raise ValueError("RRF constant k must be greater than zero.")

    scores: dict[uuid.UUID, float] = {}
    chunks: dict[uuid.UUID, Chunk] = {}

    for ranked_list in ranked_lists:
        seen_in_list: set[uuid.UUID] = set()

        for rank, (chunk, _) in enumerate(ranked_list, start=1):
            if chunk.id in seen_in_list:
                continue

            seen_in_list.add(chunk.id)
            chunks[chunk.id] = chunk
            scores[chunk.id] = scores.get(chunk.id, 0.0) + 1.0 / (k + rank)

    return sorted(
        (
            (chunks[chunk_id], score)
            for chunk_id, score in scores.items()
        ),
        key=lambda item: item[1],
        reverse=True,
    )


def hybrid_search(
    db: Session,
    query: str,
    bank_id: uuid.UUID,
    top_k: int = 10,
    candidate_k: int = 20,
    as_of: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
    rrf_k: int = 60,
) -> list[tuple[Chunk, float]]:
    """Search chunks using lexical and vector retrieval with RRF."""

    if not query.strip() or top_k <= 0 or candidate_k <= 0:
        return []

    if (period_start is None) != (period_end is None):
        raise ValueError("Both period_start and period_end must be provided.")

    if period_start is not None and period_end is not None:
        if period_start > period_end:
            raise ValueError("period_start must not be after period_end.")

    query_embedding = embedding_service.encode_query(query)

    lexical_results = search_chunks_lexically(
        db=db,
        query=query,
        bank_id=bank_id,
        top_k=candidate_k,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    vector_results = search_chunks_by_vector(
        db=db,
        query_embedding=query_embedding,
        bank_id=bank_id,
        top_k=candidate_k,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    fused_results = reciprocal_rank_fusion(
        ranked_lists=[lexical_results, vector_results],
        k=rrf_k,
    )

    return fused_results[:top_k]
