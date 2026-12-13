
import uuid
from datetime import date

from sqlalchemy import Float, and_, select
from sqlalchemy.orm import Session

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
) -> list[tuple[Chunk, float]]:
    """Search relevant chunks using cosine distance and pgvector."""

    if not query_embedding or top_k <= 0:
        return []

    if len(query_embedding) != settings.embedding_dimension:
        raise ValueError(
            f"Expected an embedding with {settings.embedding_dimension} dimensions, "
            f"got {len(query_embedding)}."
        )

    reference_date = as_of or date.today()

    cosine_distance = ChunkEmbedding.embedding.cosine_distance(
        query_embedding
    )

    similarity_score = (1.0 - cosine_distance).cast(Float).label("score")

    statement = (
        select(Chunk, similarity_score)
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
                DocumentVersion.effective_from <= reference_date,
                (
                    DocumentVersion.effective_until.is_(None)
                    | (DocumentVersion.effective_until >= reference_date)
                ),
                ChunkEmbedding.model_name == settings.embedding_model,
            )
        )
        .order_by(cosine_distance.asc())
        .limit(top_k)
    )

    results = db.execute(statement).all()

    return [(chunk, float(score)) for chunk, score in results]
