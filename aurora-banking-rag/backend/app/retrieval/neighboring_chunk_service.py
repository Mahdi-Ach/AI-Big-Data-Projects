
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk


def expand_neighboring_chunks(
    db: Session,
    ranked_chunks: list[tuple[Chunk, float]],
    max_chunks: int = 10,
    window_size: int = 1,
) -> list[Chunk]:
    """Expand retrieved chunks while preserving reranker priority."""

    if not ranked_chunks or max_chunks <= 0 or window_size < 0:
        return []

    expanded: dict[str, Chunk] = {}

    for chunk, _ in ranked_chunks:
        if len(expanded) >= max_chunks:
            break

        statement = (
            select(Chunk)
            .where(
                Chunk.document_version_id == chunk.document_version_id,
                Chunk.chunk_index >= max(0, chunk.chunk_index - window_size),
                Chunk.chunk_index <= chunk.chunk_index + window_size,
            )
            .order_by(Chunk.chunk_index.asc())
        )

        neighboring_chunks = db.scalars(statement).all()

        for neighboring_chunk in neighboring_chunks:
            chunk_id = str(neighboring_chunk.id)

            if chunk_id in expanded:
                continue

            if len(expanded) >= max_chunks:
                break

            expanded[chunk_id] = neighboring_chunk

    return list(expanded.values())
