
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
from app.retrieval.hybrid_search_service import hybrid_search


@pytest.mark.integration
def test_hybrid_search_fuses_lexical_and_vector_results(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bank = Bank(
        name="Hybrid Test Bank",
        code=f"HYBRID-{uuid.uuid4().hex[:8]}",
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
        file_path="integration/hybrid-test.pdf",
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

    query_embedding = [1.0] + [0.0] * (settings.embedding_dimension - 1)

    embedding = ChunkEmbedding(
        chunk_id=chunk.id,
        model_name=settings.embedding_model,
        embedding=query_embedding,
    )
    db_session.add(embedding)
    db_session.flush()

    monkeypatch.setattr(
        "app.retrieval.hybrid_search_service.embedding_service.encode_query",
        lambda _: query_embedding,
    )

    results = hybrid_search(
        db=db_session,
        query="frais tenue compte",
        bank_id=bank.id,
        top_k=5,
        candidate_k=10,
        as_of=date(2026, 12, 13),
    )

    assert len(results) == 1
    assert results[0][0].id == chunk.id
    assert results[0][1] == pytest.approx(2 / 61)


@pytest.mark.integration
def test_hybrid_search_does_not_return_chunks_from_another_bank(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    query_embedding = [1.0] + [0.0] * (settings.embedding_dimension - 1)

    def create_bank_with_chunk(name: str) -> tuple[Bank, Chunk]:
        bank = Bank(
            name=f"{name}-{uuid.uuid4().hex[:8]}",
            code=f"HYBRID-{uuid.uuid4().hex[:8]}",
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
            file_path="integration/hybrid-test.pdf",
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

        db_session.add(
            ChunkEmbedding(
                chunk_id=chunk.id,
                model_name=settings.embedding_model,
                embedding=query_embedding,
            )
        )
        db_session.flush()

        return bank, chunk

    bank_a, chunk_a = create_bank_with_chunk("Hybrid Bank A")
    _, chunk_b = create_bank_with_chunk("Hybrid Bank B")

    monkeypatch.setattr(
        "app.retrieval.hybrid_search_service.embedding_service.encode_query",
        lambda _: query_embedding,
    )

    results = hybrid_search(
        db=db_session,
        query="frais tenue compte",
        bank_id=bank_a.id,
        as_of=date(2026, 12, 13),
    )

    result_ids = {chunk.id for chunk, _ in results}

    assert chunk_a.id in result_ids
    assert chunk_b.id not in result_ids
    assert len(results) == 1


@pytest.mark.integration
def test_hybrid_search_only_returns_ready_and_valid_documents(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reference_date = date(2026, 12, 13)
    query_embedding = [1.0] + [0.0] * (settings.embedding_dimension - 1)

    bank = Bank(
        name=f"Hybrid Validity Bank {uuid.uuid4().hex[:8]}",
        code=f"HYBRID-VALID-{uuid.uuid4().hex[:8]}",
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
            title=f"Hybrid Document {version_number}",
            category="tariffs",
        )
        db_session.add(document)
        db_session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            file_path=f"integration/hybrid-{version_number}.pdf",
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

        db_session.add(
            ChunkEmbedding(
                chunk_id=chunk.id,
                model_name=settings.embedding_model,
                embedding=query_embedding,
            )
        )
        db_session.flush()

        return chunk

    valid_chunk = create_chunk(
        1,
        DocumentStatus.READY,
        date(2026, 1, 1),
        date(2026, 12, 31),
    )

    create_chunk(
        2,
        DocumentStatus.PENDING,
        date(2026, 1, 1),
        None,
    )

    create_chunk(
        3,
        DocumentStatus.READY,
        date(2026, 12, 14),
        None,
    )

    create_chunk(
        4,
        DocumentStatus.READY,
        date(2026, 1, 1),
        date(2026, 12, 12),
    )

    monkeypatch.setattr(
        "app.retrieval.hybrid_search_service.embedding_service.encode_query",
        lambda _: query_embedding,
    )

    results = hybrid_search(
        db=db_session,
        query="frais tenue compte",
        bank_id=bank.id,
        as_of=reference_date,
    )

    result_ids = {chunk.id for chunk, _ in results}

    assert result_ids == {valid_chunk.id}
