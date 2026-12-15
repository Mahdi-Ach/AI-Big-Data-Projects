import uuid
from datetime import date

from sqlalchemy import Float, and_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import DocumentStatus


def search_chunks_by_vector(
    db: Session,
    query_embedding: list[float],
    bank_id: uuid.UUID,
    top_k: int = 10,
    as_of: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[tuple[Chunk, float]]:
    """Search chunks using cosine distance and pgvector."""

    if not query_embedding or top_k <= 0:
        return []

    if len(query_embedding) != settings.embedding_dimension:
        raise ValueError(
            f"Expected an embedding with {settings.embedding_dimension} dimensions, "
            f"got {len(query_embedding)}."
        )

    reference_date = as_of or date.today()

    temporal_filters = (
        and_(
            DocumentVersion.effective_from <= period_end,
            (
                DocumentVersion.effective_until.is_(None)
                | (DocumentVersion.effective_until >= period_start)
            ),
        )
        if period_start is not None and period_end is not None
        else and_(
            DocumentVersion.effective_from <= reference_date,
            (
                DocumentVersion.effective_until.is_(None)
                | (DocumentVersion.effective_until >= reference_date)
            ),
        )
    )

    cosine_distance = ChunkEmbedding.embedding.cosine_distance(
        query_embedding
    )

    similarity_score = (1.0 - cosine_distance).cast(Float).label("score")

    statement = (
        select(Chunk, similarity_score)
        .options(
            selectinload(Chunk.document_version).selectinload(
                DocumentVersion.document
            )
        )
        .join(
            ChunkEmbedding,
            Chunk.id == ChunkEmbedding.chunk_id,
        )
        .join(
            DocumentVersion,
            Chunk.document_version_id == DocumentVersion.id,
        )
        .join(
            Document,
            DocumentVersion.document_id == Document.id,
        )
        .where(
            and_(
                Document.bank_id == bank_id,
                DocumentVersion.status == DocumentStatus.READY,
                temporal_filters,
                ChunkEmbedding.model_name == settings.embedding_model,
            )
        )
        .order_by(cosine_distance.asc())
        .limit(top_k)
    )

    results = db.execute(statement).all()

    return [(chunk, float(score)) for chunk, score in results]
