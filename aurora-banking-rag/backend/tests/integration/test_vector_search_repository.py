
import uuid
from datetime import date

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.bank import Bank
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import ContentType, DocumentStatus
from app.repositories.vector_search_repository import search_chunks_by_vector


@pytest.mark.integration
def test_search_returns_matching_chunk(db_session: Session) -> None:
    bank = Bank(
        name="Vector Integration Test Bank",
        code=f"VECTOR-{uuid.uuid4().hex[:8]}",
    )
    db_session.add(bank)
    db_session.flush()

    document = Document(
        bank_id=bank.id,
        title="Tarifs bancaires",
        category="tariffs",
    )
    db_session.add(document)
    db_session.flush()

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        file_path="integration/vector-test.pdf",
        file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
        language="fr",
        effective_from=date(2026, 1, 1),
        status=DocumentStatus.READY,
    )
    db_session.add(version)
    db_session.flush()

    chunk = Chunk(
        document_version_id=version.id,
        content="Les frais de tenue de compte sont gratuits.",
        content_type=ContentType.TEXT,
        page_number=1,
        chunk_index=0,
        token_count=10,
        metadata_={},
    )
    db_session.add(chunk)
    db_session.flush()

    embedding = ChunkEmbedding(
        chunk_id=chunk.id,
        model_name=settings.embedding_model,
        embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
    )
    db_session.add(embedding)
    db_session.flush()

    results = search_chunks_by_vector(
        db=db_session,
        query_embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        bank_id=bank.id,
        top_k=5,
        as_of=date(2026, 12, 13),
    )

    assert len(results) == 1
    assert results[0][0].id == chunk.id
    assert results[0][1] == pytest.approx(1.0, abs=1e-5)


@pytest.mark.integration
def test_search_does_not_return_chunks_from_another_bank(
    db_session: Session,
) -> None:
    def create_bank_with_chunk(name: str) -> tuple[Bank, Chunk]:
        bank = Bank(
            name=f"{name}-{uuid.uuid4().hex[:8]}",
            code=f"VECTOR-{uuid.uuid4().hex[:8]}",
        )
        db_session.add(bank)
        db_session.flush()

        document = Document(
            bank_id=bank.id,
            title="Tarifs bancaires",
            category="tariffs",
        )
        db_session.add(document)
        db_session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=1,
            file_path="integration/vector-test.pdf",
            file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
            language="fr",
            effective_from=date(2026, 1, 1),
            status=DocumentStatus.READY,
        )
        db_session.add(version)
        db_session.flush()

        chunk = Chunk(
            document_version_id=version.id,
            content="Les frais de tenue de compte sont gratuits.",
            content_type=ContentType.TEXT,
            page_number=1,
            chunk_index=0,
            token_count=10,
            metadata_={},
        )
        db_session.add(chunk)
        db_session.flush()

        embedding = ChunkEmbedding(
            chunk_id=chunk.id,
            model_name=settings.embedding_model,
            embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        )
        db_session.add(embedding)
        db_session.flush()

        return bank, chunk

    bank_a, chunk_a = create_bank_with_chunk("Vector Bank A")
    _, chunk_b = create_bank_with_chunk("Vector Bank B")

    results = search_chunks_by_vector(
        db=db_session,
        query_embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        bank_id=bank_a.id,
        top_k=5,
        as_of=date(2026, 12, 13),
    )

    result_ids = {chunk.id for chunk, _ in results}

    assert chunk_a.id in result_ids
    assert chunk_b.id not in result_ids
    assert len(results) == 1


@pytest.mark.integration
def test_search_only_returns_ready_and_valid_documents(
    db_session: Session,
) -> None:
    reference_date = date(2026, 12, 13)

    bank = Bank(
        name=f"Vector Validity Bank {uuid.uuid4().hex[:8]}",
        code=f"VECTOR-VALID-{uuid.uuid4().hex[:8]}",
    )
    db_session.add(bank)
    db_session.flush()

    def create_chunk(
        version_number: int,
        status: DocumentStatus,
        effective_from: date,
        effective_until: date | None,
    ) -> Chunk:
        document = Document(
            bank_id=bank.id,
            title=f"Vector Document {version_number}",
            category="tariffs",
        )
        db_session.add(document)
        db_session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            file_path=f"integration/vector-{version_number}.pdf",
            file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
            language="fr",
            effective_from=effective_from,
            effective_until=effective_until,
            status=status,
        )
        db_session.add(version)
        db_session.flush()

        chunk = Chunk(
            document_version_id=version.id,
            content="Les frais de tenue de compte sont gratuits.",
            content_type=ContentType.TEXT,
            page_number=1,
            chunk_index=0,
            token_count=10,
            metadata_={},
        )
        db_session.add(chunk)
        db_session.flush()

        embedding = ChunkEmbedding(
            chunk_id=chunk.id,
            model_name=settings.embedding_model,
            embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        )
        db_session.add(embedding)
        db_session.flush()

        return chunk

    valid_chunk = create_chunk(
        version_number=1,
        status=DocumentStatus.READY,
        effective_from=date(2026, 1, 1),
        effective_until=date(2026, 12, 31),
    )

    create_chunk(
        version_number=2,
        status=DocumentStatus.PENDING,
        effective_from=date(2026, 1, 1),
        effective_until=None,
    )

    create_chunk(
        version_number=3,
        status=DocumentStatus.READY,
        effective_from=date(2026, 12, 14),
        effective_until=None,
    )

    create_chunk(
        version_number=4,
        status=DocumentStatus.READY,
        effective_from=date(2026, 1, 1),
        effective_until=date(2026, 12, 12),
    )

    results = search_chunks_by_vector(
        db=db_session,
        query_embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        bank_id=bank.id,
        top_k=5,
        as_of=reference_date,
    )

    result_ids = {chunk.id for chunk, _ in results}

    assert result_ids == {valid_chunk.id}


@pytest.mark.integration
def test_search_includes_documents_on_validity_boundary_dates(
    db_session: Session,
) -> None:
    reference_date = date(2026, 12, 13)

    bank = Bank(
        name=f"Vector Boundary Bank {uuid.uuid4().hex[:8]}",
        code=f"VECTOR-BOUNDARY-{uuid.uuid4().hex[:8]}",
    )
    db_session.add(bank)
    db_session.flush()

    def create_valid_chunk(
        version_number: int,
        effective_from: date,
        effective_until: date | None,
    ) -> Chunk:
        document = Document(
            bank_id=bank.id,
            title=f"Vector Boundary Document {version_number}",
            category="tariffs",
        )
        db_session.add(document)
        db_session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            file_path=f"integration/vector-boundary-{version_number}.pdf",
            file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
            language="fr",
            effective_from=effective_from,
            effective_until=effective_until,
            status=DocumentStatus.READY,
        )
        db_session.add(version)
        db_session.flush()

        chunk = Chunk(
            document_version_id=version.id,
            content="Les frais de tenue de compte sont gratuits.",
            content_type=ContentType.TEXT,
            page_number=1,
            chunk_index=0,
            token_count=10,
            metadata_={},
        )
        db_session.add(chunk)
        db_session.flush()

        embedding = ChunkEmbedding(
            chunk_id=chunk.id,
            model_name=settings.embedding_model,
            embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        )
        db_session.add(embedding)
        db_session.flush()

        return chunk

    starts_today = create_valid_chunk(
        version_number=1,
        effective_from=reference_date,
        effective_until=None,
    )

    expires_today = create_valid_chunk(
        version_number=2,
        effective_from=date(2026, 1, 1),
        effective_until=reference_date,
    )

    results = search_chunks_by_vector(
        db=db_session,
        query_embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        bank_id=bank.id,
        top_k=5,
        as_of=reference_date,
    )

    result_ids = {chunk.id for chunk, _ in results}

    assert result_ids == {starts_today.id, expires_today.id}
@pytest.mark.integration
def test_search_excludes_2026_document_for_requested_2025_period(
    db_session: Session,
) -> None:
    bank = Bank(
        name=f"Historical Bank {uuid.uuid4().hex[:8]}",
        code=f"HIST-{uuid.uuid4().hex[:8]}",
    )
    db_session.add(bank)
    db_session.flush()

    document = Document(
        bank_id=bank.id,
        title="Tarifs bancaires 2026",
        category="tariffs",
    )
    db_session.add(document)
    db_session.flush()

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        file_path="integration/tariffs-2026.pdf",
        file_hash=uuid.uuid4().hex + uuid.uuid4().hex,
        language="fr",
        effective_from=date(2026, 1, 1),
        status=DocumentStatus.READY,
    )
    db_session.add(version)
    db_session.flush()

    chunk = Chunk(
        document_version_id=version.id,
        content="Les frais de tenue de compte sont de 2 euros.",
        content_type=ContentType.TEXT,
        page_number=1,
        chunk_index=0,
        token_count=10,
        metadata_={},
    )
    db_session.add(chunk)
    db_session.flush()

    results = search_chunks_by_vector(
        db=db_session,
        query_embedding=[1.0] + [0.0] * (settings.embedding_dimension - 1),
        bank_id=bank.id,
        top_k=5,
        period_start=date(2025, 1, 1),
        period_end=date(2025, 12, 31),
    )

    assert results == []
