import re
import uuid
from datetime import date

from sqlalchemy import Float, and_, func, select
from sqlalchemy.orm import Session, selectinload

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
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[tuple[Chunk, float]]:
    """Search relevant chunks using PostgreSQL full-text search."""

    if not query.strip() or top_k <= 0:
        return []

    query_terms = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    or_query = " OR ".join(query_terms)

    search_query = func.websearch_to_tsquery("french", or_query)

    relevance_score = (
        func.ts_rank_cd(Chunk.search_vector, search_query)
        .cast(Float)
        .label("score")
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

    statement = (
        select(Chunk, relevance_score)
        .options(
            selectinload(Chunk.document_version).selectinload(
                DocumentVersion.document
            )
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
                Chunk.search_vector.op("@@")(search_query),
            )
        )
        .order_by(relevance_score.desc())
        .limit(top_k)
    )

    results = db.execute(statement).all()

    return [(chunk, float(score)) for chunk, score in results]
