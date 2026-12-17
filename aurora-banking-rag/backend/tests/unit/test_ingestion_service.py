
import hashlib
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from app.ingestion.chunker import IngestionChunk
from app.models.chunk import Chunk
from app.models.enums import ContentType, PricingType, TariffValidityStatus
from app.models.tariff_information import TariffInformation
from app.services.ingestion_service import IngestionService


@pytest.fixture
def service() -> IngestionService:
    embedding_service = MagicMock()
    embedding_service.model_name = "intfloat/multilingual-e5-small"
    embedding_service.encode_passages.return_value = [[0.1] * 384]

    chunker = MagicMock()
    chunker.chunk_elements.return_value = [
        IngestionChunk(
            page_number=1,
            chunk_index=0,
            content_type=ContentType.TEXT,
            content="Les frais de tenue de compte sont gratuits.",
            token_count=10,
            metadata={},
        )
    ]

    return IngestionService(
        embedding_service_instance=embedding_service,
        chunker=chunker,
    )


@pytest.fixture
def fake_pdf(tmp_path: Path) -> Path:
    pdf_path = tmp_path / "tarifs.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 fake PDF content")
    return pdf_path


def test_rejects_missing_pdf(service: IngestionService) -> None:
    with pytest.raises(FileNotFoundError):
        service.ingest_pdf(
            db=MagicMock(),
            bank_id=uuid4(),
            file_path="missing.pdf",
            title="Tarifs",
            category="tariffs",
            effective_from=date(2025, 1, 1),
        )


def test_rejects_non_pdf_file(
    service: IngestionService,
    tmp_path: Path,
) -> None:
    file_path = tmp_path / "document.txt"
    file_path.write_text("Not a PDF", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF"):
        service.ingest_pdf(
            db=MagicMock(),
            bank_id=uuid4(),
            file_path=file_path,
            title="Tarifs",
            category="tariffs",
            effective_from=date(2025, 1, 1),
        )


def test_rejects_invalid_effective_dates(
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    with pytest.raises(ValueError, match="effective_until"):
        service.ingest_pdf(
            db=MagicMock(),
            bank_id=uuid4(),
            file_path=fake_pdf,
            title="Tarifs",
            category="tariffs",
            effective_from=date(2025, 6, 1),
            effective_until=date(2025, 1, 1),
        )


def test_rejects_already_ingested_pdf(
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()
    existing_version = MagicMock()
    existing_version.id = uuid4()
    db.scalar.return_value = existing_version

    with pytest.raises(ValueError, match="already been ingested"):
        service.ingest_pdf(
            db=db,
            bank_id=uuid4(),
            file_path=fake_pdf,
            title="Tarifs",
            category="tariffs",
            effective_from=date(2025, 1, 1),
        )

    db.get.assert_not_called()


def test_rejects_unknown_bank(
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()
    db.scalar.return_value = None
    db.get.return_value = None

    with pytest.raises(ValueError, match="Bank not found"):
        service.ingest_pdf(
            db=db,
            bank_id=uuid4(),
            file_path=fake_pdf,
            title="Tarifs",
            category="tariffs",
            effective_from=date(2025, 1, 1),
        )


def test_calculates_sha256_hash(
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    expected_hash = hashlib.sha256(fake_pdf.read_bytes()).hexdigest()

    assert service._calculate_file_hash(fake_pdf) == expected_hash


@patch("app.services.ingestion_service.extract_pdf")
def test_marks_version_as_failed_when_extraction_fails(
    mock_extract: MagicMock,
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()
    document = MagicMock()
    document.id = uuid4()
    document_version = MagicMock()
    document_version.id = uuid4()
    document_version.version_number = 1

    db.scalar.side_effect = [None, document, 0]
    db.get.return_value = MagicMock()

    with patch.object(
        service,
        "_find_or_create_document",
        return_value=document,
    ), patch.object(
        service,
        "_get_next_version_number",
        return_value=1,
    ):
        db.refresh.side_effect = lambda instance: None
        db.add.side_effect = lambda instance: (
            setattr(instance, "id", document_version.id)
            if instance.__class__.__name__ == "DocumentVersion"
            else None
        )

        mock_extract.side_effect = ValueError("Invalid PDF content")

        with pytest.raises(ValueError, match="Invalid PDF"):
            service.ingest_pdf(
                db=db,
                bank_id=uuid4(),
                file_path=fake_pdf,
                title="Tarifs",
                category="tariffs",
                effective_from=date(2025, 1, 1),
            )

    db.rollback.assert_called_once()
    db.commit.assert_called()


def test_embedding_service_is_injected(
    service: IngestionService,
) -> None:
    assert service.embedding_service.model_name == (
        "intfloat/multilingual-e5-small"
    )
def test_persists_structured_tariffs_with_their_source_chunks(
    service: IngestionService,
) -> None:
    table_chunk = IngestionChunk(
        page_number=1,
        chunk_index=0,
        content_type=ContentType.TABLE,
        content="Tenue de compte : 2,00 EUR",
        token_count=10,
        metadata={
            "headers": ["Service", "Tarif"],
            "rows": [["Tenue de compte", "2,00 EUR"]],
            "section_title": "Comptes",
            "footnotes": [],
        },
    )

    text_chunk = IngestionChunk(
        page_number=1,
        chunk_index=1,
        content_type=ContentType.TEXT,
        content="Les frais sont applicables selon les conditions.",
        token_count=10,
        metadata={},
    )

    db = MagicMock()
    document_version_id = uuid4()

    def assign_chunk_ids(chunks: list[Chunk]) -> None:
        for chunk in chunks:
            chunk.id = uuid4()

    db.flush.side_effect = lambda: assign_chunk_ids(db.add_all.call_args_list[0].args[0])

    service._create_chunks_and_embeddings(
        db=db,
        document_version_id=document_version_id,
        chunks=[table_chunk, text_chunk],
        embeddings=[[0.1] * 384, [0.2] * 384],
    )

    added_objects = [
        obj
        for call in db.add_all.call_args_list
        for obj in call.args[0]
    ]

    tariff_records = [
        obj for obj in added_objects
        if isinstance(obj, TariffInformation)
    ]

    assert len(tariff_records) == 1

    tariff = tariff_records[0]
    assert tariff.service_name == "Tenue de compte"
    assert tariff.amount == Decimal("2.00")
    assert tariff.currency == "EUR"
    assert tariff.pricing_type == PricingType.FIXED
    assert tariff.validity_status == TariffValidityStatus.UNKNOWN
    assert tariff.effective_from is None
    assert tariff.effective_until is None

    database_chunks = [
        obj for obj in db.add_all.call_args_list[0].args[0]
    ]
    assert tariff.chunk_id == database_chunks[0].id

def test_build_embedding_text_includes_section_for_text() -> None:
    chunk = IngestionChunk(
        page_number=1,
        chunk_index=0,
        content_type=ContentType.TEXT,
        content="L'emprunteur doit presenter des revenus reguliers.",
        token_count=10,
        metadata={
            "section_title": "2. Conditions generales",
        },
    )

    result = IngestionService._build_embedding_text(chunk)

    assert "Rubrique : 2. Conditions generales" in result
    assert "Type de contenu : texte" in result
    assert chunk.content in result


def test_build_embedding_text_includes_section_and_headers_for_table() -> None:
    chunk = IngestionChunk(
        page_number=1,
        chunk_index=0,
        content_type=ContentType.TABLE,
        content="Offre | Tarif\nEssentiel | 1,50 EUR",
        token_count=10,
        metadata={
            "section_title": "1. Comptes",
            "headers": ["Offre", "Tarif"],
        },
    )

    result = IngestionService._build_embedding_text(chunk)

    assert "Rubrique : 1. Comptes" in result
    assert "Type de contenu : tableau" in result
    assert "Colonnes : Offre | Tarif" in result
    assert chunk.content in result


def test_build_embedding_text_includes_section_for_qa() -> None:
    chunk = IngestionChunk(
        page_number=1,
        chunk_index=0,
        content_type=ContentType.QA,
        content="Question : Quels sont les frais ?\nRéponse : Gratuit.",
        token_count=10,
        metadata={
            "section_title": "3. Tarification",
        },
    )

    result = IngestionService._build_embedding_text(chunk)

    assert "Rubrique : 3. Tarification" in result
    assert "Type de contenu : question-réponse" in result
    assert chunk.content in result

def test_reindex_rejects_unknown_document_version(
    service: IngestionService,
) -> None:
    db = MagicMock()
    db.get.return_value = None

    with pytest.raises(ValueError, match="Document version not found"):
        service.reindex_document_version(
            db=db,
            document_version_id=uuid4(),
        )

    db.delete.assert_not_called()
    db.commit.assert_not_called()


def test_reindex_rejects_missing_pdf(
    service: IngestionService,
) -> None:
    db = MagicMock()
    document_version = MagicMock()
    document_version.file_path = "missing.pdf"
    db.get.return_value = document_version

    with pytest.raises(FileNotFoundError):
        service.reindex_document_version(
            db=db,
            document_version_id=uuid4(),
        )

    db.delete.assert_not_called()
    db.commit.assert_not_called()


@patch("app.services.ingestion_service.extract_pdf")
def test_reindex_preserves_old_chunks_when_extraction_fails(
    mock_extract: MagicMock,
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()
    document_version = MagicMock()
    document_version.id = uuid4()
    document_version.file_path = str(fake_pdf)
    db.get.return_value = document_version

    mock_extract.side_effect = ValueError("Invalid PDF content")

    with pytest.raises(ValueError, match="Invalid PDF"):
        service.reindex_document_version(
            db=db,
            document_version_id=document_version.id,
        )

    db.delete.assert_not_called()
    db.rollback.assert_called_once()
    db.commit.assert_not_called()


@patch("app.services.ingestion_service.detect_page_structure")
@patch("app.services.ingestion_service.extract_pdf")
def test_reindex_replaces_chunks_and_preserves_version_identity(
    mock_extract: MagicMock,
    mock_detect: MagicMock,
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()

    document_version = MagicMock()
    document_version.id = uuid4()
    document_version.document_id = uuid4()
    document_version.version_number = 2
    document_version.file_hash = "a" * 64
    document_version.file_path = str(fake_pdf)

    old_chunk = MagicMock()
    db.get.return_value = document_version
    db.scalars.return_value.all.return_value = [old_chunk]

    page = MagicMock()
    mock_extract.return_value = [page]
    mock_detect.return_value = [MagicMock()]

    service.tariff_extractor.extract_validity_period = MagicMock(
        return_value=(None, None)
    )

    service.embedding_service.encode_passages.return_value = [
        [0.1] * 384
    ]

    with patch.object(
        service,
        "_create_chunks_and_embeddings",
    ) as mock_persist:
        result = service.reindex_document_version(
            db=db,
            document_version_id=document_version.id,
        )

    db.delete.assert_called_once_with(old_chunk)
    db.flush.assert_called_once()
    mock_persist.assert_called_once()

    assert mock_persist.call_args.kwargs["document_version_id"] == (
        document_version.id
    )

    db.commit.assert_called_once()
    db.rollback.assert_not_called()

    assert result.document_id == document_version.document_id
    assert result.document_version_id == document_version.id
    assert result.version_number == 2
    assert result.file_hash == "a" * 64
    assert result.chunks_count == 1
    assert result.embeddings_count == 1

@patch("app.services.ingestion_service.detect_page_structure")
@patch("app.services.ingestion_service.extract_pdf")
def test_reindex_rolls_back_when_new_chunks_persistence_fails(
    mock_extract: MagicMock,
    mock_detect: MagicMock,
    service: IngestionService,
    fake_pdf: Path,
) -> None:
    db = MagicMock()

    document_version = MagicMock()
    document_version.id = uuid4()
    document_version.file_path = str(fake_pdf)

    old_chunk = MagicMock()
    db.get.return_value = document_version
    db.scalars.return_value.all.return_value = [old_chunk]

    mock_extract.return_value = [MagicMock()]
    mock_detect.return_value = [MagicMock()]

    service.tariff_extractor.extract_validity_period = MagicMock(
        return_value=(None, None)
    )

    service.embedding_service.encode_passages.return_value = [
        [0.1] * 384
    ]

    with patch.object(
        service,
        "_create_chunks_and_embeddings",
        side_effect=RuntimeError("Database persistence failed"),
    ):
        with pytest.raises(
            RuntimeError,
            match="Database persistence failed",
        ):
            service.reindex_document_version(
                db=db,
                document_version_id=document_version.id,
            )

    db.delete.assert_called_once_with(old_chunk)
    db.flush.assert_called_once()
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
