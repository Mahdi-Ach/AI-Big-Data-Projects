
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.retrieval.hybrid_search_service import hybrid_search
from app.retrieval.reranker_service import reranker_service


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    bank_id: uuid.UUID,
    top_k: int = 5,
    candidate_k: int = 20,
    as_of: date | None = None,
) -> list[tuple[Chunk, float]]:
    """Retrieve and rerank the most relevant chunks for a query."""

    if not query.strip() or top_k <= 0 or candidate_k <= 0:
        return []

    candidates = hybrid_search(
        db=db,
        query=query,
        bank_id=bank_id,
        top_k=candidate_k,
        candidate_k=candidate_k,
        as_of=as_of,
    )

    if not candidates:
        return []

    candidate_chunks = [
        chunk
        for chunk, _ in candidates
    ]

    return reranker_service.rerank(
        query=query,
        chunks=candidate_chunks,
        top_k=top_k,
    )
