import math
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import (
    EMBEDDING_DIMENSION,
    MODEL_NAME,
)
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion, IngestionStatus


@dataclass(frozen=True)
class VectorSearchResult:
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
    cosine_distance: float
    similarity_score: float


def _validate_query_embedding(embedding: list[float]) -> None:
    if len(embedding) != EMBEDDING_DIMENSION:
        raise ValueError(f"Query embedding must contain {EMBEDDING_DIMENSION} dimensions.")

    if not all(math.isfinite(value) for value in embedding):
        raise ValueError("Query embedding must contain only finite values.")


def _validate_effective_at(value: datetime | None) -> None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("effective_at must be timezone-aware.")


def build_vector_search_statement(
    query_embedding: list[float],
    *,
    top_k: int = 5,
    embedding_model: str = MODEL_NAME,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
):
    _validate_query_embedding(query_embedding)
    _validate_effective_at(effective_at)

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if not embedding_model.strip():
        raise ValueError("embedding_model must not be empty.")

    distance = ChunkEmbedding.embedding.cosine_distance(query_embedding)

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
            distance.label("cosine_distance"),
        )
        .join(Chunk, ChunkEmbedding.chunk_id == Chunk.id)
        .join(
            DocumentVersion,
            Chunk.document_version_id == DocumentVersion.id,
        )
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(
            ChunkEmbedding.embedding_model == embedding_model,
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

    return statement.order_by(distance.asc()).limit(top_k)


def search_similar_chunks(
    session: Session,
    query_embedding: list[float],
    *,
    top_k: int = 5,
    embedding_model: str = MODEL_NAME,
    bank_name: str | None = None,
    category: str | None = None,
    language: str | None = None,
    effective_at: datetime | None = None,
) -> list[VectorSearchResult]:
    statement = build_vector_search_statement(
        query_embedding,
        top_k=top_k,
        embedding_model=embedding_model,
        bank_name=bank_name,
        category=category,
        language=language,
        effective_at=effective_at,
    )

    rows = session.execute(statement).all()

    results = []
    for row in rows:
        distance = float(row[14])
        results.append(
            VectorSearchResult(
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
                cosine_distance=distance,
                similarity_score=1.0 - distance,
            )
        )

    return results
