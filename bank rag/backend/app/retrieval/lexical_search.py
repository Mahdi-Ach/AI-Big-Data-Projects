from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion, IngestionStatus


@dataclass(frozen=True)
class LexicalSearchResult:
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
    rank_score: float


def _validate_effective_at(value: datetime | None) -> None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("effective_at must be timezone-aware.")


def build_lexical_search_statement(
    query: str,
    *,
    top_k: int = 5,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
):
    if not query.strip():
        raise ValueError("query must not be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    _validate_effective_at(effective_at)

    search_query = func.websearch_to_tsquery("simple", query)
    rank = func.ts_rank_cd(Chunk.search_vector, search_query)

    statement = (
        select(
            Chunk.id,
            Chunk.content,
            Chunk.chunk_index,
            Chunk.page_number,
            Document.id,
            Document.bank_name,
            Document.title,
            Document.category,
            Document.language,
            Document.source_url,
            DocumentVersion.id,
            DocumentVersion.version_number,
            DocumentVersion.effective_from,
            DocumentVersion.effective_until,
            rank.label("rank_score"),
        )
        .join(
            DocumentVersion,
            Chunk.document_version_id == DocumentVersion.id,
        )
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(
            Chunk.search_vector.op("@@")(search_query),
            DocumentVersion.ingestion_status == IngestionStatus.COMPLETED,
        )
    )

    if bank_name is not None:
        statement = statement.where(Document.bank_name == bank_name)

    if category is not None:
        statement = statement.where(Document.category == category)

    if language is not None:
        statement = statement.where(Document.language == language)

    if effective_at is not None:
        statement = statement.where(
            DocumentVersion.effective_from <= effective_at,
            (
                DocumentVersion.effective_until.is_(None)
                | (DocumentVersion.effective_until > effective_at)
            ),
        )

    return statement.order_by(rank.desc()).limit(top_k)


def search_lexical_chunks(
    session: Session,
    query: str,
    *,
    top_k: int = 5,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
) -> list[LexicalSearchResult]:
    statement = build_lexical_search_statement(
        query,
        top_k=top_k,
        bank_name=bank_name,
        category=category,
        language=language,
        effective_at=effective_at,
    )

    rows = session.execute(statement).all()

    return [
        LexicalSearchResult(
            chunk_id=row[0],
            content=row[1],
            chunk_index=row[2],
            page_number=row[3],
            document_id=row[4],
            bank_name=row[5],
            title=row[6],
            category=row[7],
            language=row[8],
            source_url=row[9],
            version_id=row[10],
            version_number=row[11],
            effective_from=row[12],
            effective_until=row[13],
            rank_score=float(row[14]),
        )
        for row in rows
    ]
