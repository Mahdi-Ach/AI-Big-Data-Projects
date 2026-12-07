import hashlib
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import EMBEDDING_DIMENSION
from app.ingestion.pdf_extractor import ExtractedPage, ExtractedPDF
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import (
    DocumentVersion,
    IngestionStatus,
)
from app.services import ingestion_service
from app.services.ingestion_service import IngestionService


class FakeTokenizer:
    def encode(
        self,
        text: str,
        *,
        add_special_tokens: bool = True,
    ) -> list[int]:
        return [ord(char) for char in text]

    def decode(
        self,
        token_ids: list[int],
        *,
        skip_special_tokens: bool = True,
        clean_up_tokenization_spaces: bool = True,
    ) -> str:
        return "".join(chr(token) for token in token_ids)


class FakeEmbeddingGenerator:
    def encode_passages(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * (EMBEDDING_DIMENSION - 1) for _ in texts]


@pytest.fixture
def extracted_pdf() -> ExtractedPDF:
    return ExtractedPDF(
        filename="tarifs.pdf",
        page_count=1,
        metadata={"title": "Tarifs bancaires"},
        pages=[
            ExtractedPage(
                page_number=1,
                text="Compte Essentiel : cotisation mensuelle de 1,50 EUR",
            )
        ],
    )


@pytest.fixture
def fake_session() -> MagicMock:
    session = MagicMock(spec=Session)
    added_objects: list[object] = []

    def add_object(obj: object) -> None:
        added_objects.append(obj)

    def flush_objects() -> None:
        obj = added_objects[-1]
        if getattr(obj, "id", None) is None:
            obj.id = uuid4()  # type: ignore[attr-defined]

    session.add.side_effect = add_object
    session.flush.side_effect = flush_objects
    session.added_objects = added_objects

    return session


@pytest.fixture
def service(
    fake_session: MagicMock,
    extracted_pdf: ExtractedPDF,
    monkeypatch: pytest.MonkeyPatch,
) -> IngestionService:
    monkeypatch.setattr(
        ingestion_service,
        "extract_pdf",
        lambda _: extracted_pdf,
    )

    return IngestionService(
        db=fake_session,
        tokenizer=FakeTokenizer(),
        embedding_generator=FakeEmbeddingGenerator(),  # type: ignore[arg-type]
    )


def ingest(service: IngestionService, file_path: Path):
    return service.ingest_pdf(
        file_path,
        bank_name="Banque de test",
        title="Tarifs bancaires",
        category="tariffs",
        language="fr",
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_ingestion_persists_document_chunks_and_embeddings(
    service: IngestionService,
    fake_session: MagicMock,
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "tarifs.pdf"
    pdf_path.write_bytes(b"fake PDF content")

    result = ingest(service, pdf_path)

    objects = fake_session.added_objects

    documents = [obj for obj in objects if isinstance(obj, Document)]
    versions = [obj for obj in objects if isinstance(obj, DocumentVersion)]
    chunks = [obj for obj in objects if isinstance(obj, Chunk)]
    embeddings = [obj for obj in objects if isinstance(obj, ChunkEmbedding)]

    assert len(documents) == 1
    assert len(versions) == 1
    assert len(chunks) >= 1
    assert len(embeddings) == len(chunks)

    assert versions[0].ingestion_status == IngestionStatus.COMPLETED
    assert result.document_id == documents[0].id
    assert result.version_id == versions[0].id
    assert result.chunk_count == len(chunks)
    assert result.embedding_count == len(embeddings)

    expected_hash = hashlib.sha256(b"fake PDF content").hexdigest()
    assert result.file_hash == expected_hash

    fake_session.commit.assert_called_once()
    fake_session.rollback.assert_not_called()


def test_ingestion_rejects_pdf_without_extractable_text(
    service: IngestionService,
    fake_session: MagicMock,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pdf_path = tmp_path / "empty.pdf"
    pdf_path.write_bytes(b"fake PDF content")

    empty_pdf = ExtractedPDF(
        filename="empty.pdf",
        page_count=1,
        metadata={},
        pages=[ExtractedPage(page_number=1, text="   ")],
    )

    monkeypatch.setattr(
        ingestion_service,
        "extract_pdf",
        lambda _: empty_pdf,
    )

    with pytest.raises(ValueError, match="no extractable text"):
        ingest(service, pdf_path)

    fake_session.add.assert_not_called()
    fake_session.commit.assert_not_called()


def test_ingestion_rolls_back_when_commit_fails(
    service: IngestionService,
    fake_session: MagicMock,
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "tarifs.pdf"
    pdf_path.write_bytes(b"fake PDF content")
    fake_session.commit.side_effect = RuntimeError("Database failure")

    with pytest.raises(RuntimeError, match="Database failure"):
        ingest(service, pdf_path)

    fake_session.rollback.assert_called_once()


def test_ingestion_rejects_naive_effective_date(
    service: IngestionService,
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "tarifs.pdf"
    pdf_path.write_bytes(b"fake PDF content")

    with pytest.raises(ValueError, match="timezone-aware"):
        service.ingest_pdf(
            pdf_path,
            bank_name="Banque de test",
            title="Tarifs bancaires",
            category="tariffs",
            language="fr",
            effective_from=datetime(2026, 1, 1),
        )


def test_ingestion_rejects_invalid_version_number(
    service: IngestionService,
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "tarifs.pdf"
    pdf_path.write_bytes(b"fake PDF content")

    with pytest.raises(ValueError, match="version_number"):
        service.ingest_pdf(
            pdf_path,
            bank_name="Banque de test",
            title="Tarifs bancaires",
            category="tariffs",
            language="fr",
            effective_from=datetime(2026, 1, 1, tzinfo=UTC),
            version_number=0,
        )
