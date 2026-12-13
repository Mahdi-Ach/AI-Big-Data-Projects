import uuid
from datetime import date

from sqlalchemy import Float, and_, func, select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import DocumentStatus


def search_chunks_lexically(
    db: Session,
    query: str,
    bank_id: uuid.UUID,
    top_k: int = 10,
    as_of: date | None = None,
) -> list[tuple[Chunk, float]]:
    """Search relevant chunks using PostgreSQL full-text search."""

    if not query.strip():
        return []

    if top_k <= 0:
        return []

    search_query = func.plainto_tsquery("simple", query)

    relevance_score = (
        func.ts_rank_cd(
            Chunk.search_vector,
            search_query,
        )
        .cast(Float)
        .label("score")
    )

    statement = (
        select(Chunk, relevance_score)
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
                DocumentVersion.effective_from <= (as_of or date.today()),
                (
                    DocumentVersion.effective_until.is_(None)
                    | (DocumentVersion.effective_until >= (as_of or date.today()))
                ),
                Chunk.search_vector.op("@@")(search_query),
            )
        )
        .order_by(relevance_score.desc())
        .limit(top_k)
    )

    results = db.execute(statement).all()

    return [(chunk, float(score)) for chunk, score in results]
