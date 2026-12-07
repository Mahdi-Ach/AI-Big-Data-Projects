from pathlib import Path

import pymupdf
import pytest

from app.ingestion.pdf_extractor import (
    PDFExtractionError,
    extract_pdf,
)


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """Crée un PDF de deux pages pour les tests."""
    file_path = tmp_path / "sample.pdf"

    with pymupdf.open() as document:
        first_page = document.new_page()
        first_page.insert_text((72, 72), "Compte bancaire : 1,50 EUR par mois.")

        second_page = document.new_page()
        second_page.insert_text((72, 72), "Carte bancaire : gratuite.")

        document.save(file_path)

    return file_path


def test_extract_pdf_returns_document_information(sample_pdf: Path) -> None:
    result = extract_pdf(sample_pdf)

    assert result.filename == "sample.pdf"
    assert result.page_count == 2
    assert len(result.pages) == 2
    assert result.has_text is True


def test_extract_pdf_preserves_page_numbers(sample_pdf: Path) -> None:
    result = extract_pdf(sample_pdf)

    assert result.pages[0].page_number == 1
    assert result.pages[1].page_number == 2


def test_extract_pdf_extracts_page_text(sample_pdf: Path) -> None:
    result = extract_pdf(sample_pdf)

    assert "1,50 EUR" in result.pages[0].text
    assert "Carte bancaire" in result.pages[1].text


def test_extract_pdf_detects_empty_pdf(tmp_path: Path) -> None:
    file_path = tmp_path / "empty.pdf"

    with pymupdf.open() as document:
        document.new_page()
        document.save(file_path)

    result = extract_pdf(file_path)

    assert result.page_count == 1
    assert result.has_text is False


def test_extract_pdf_raises_when_file_does_not_exist(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_pdf(tmp_path / "missing.pdf")


def test_extract_pdf_rejects_non_pdf_file(tmp_path: Path) -> None:
    file_path = tmp_path / "document.txt"
    file_path.write_text("Not a PDF", encoding="utf-8")

    with pytest.raises(ValueError, match="must have a .pdf extension"):
        extract_pdf(file_path)


def test_extract_pdf_rejects_invalid_pdf(tmp_path: Path) -> None:
    file_path = tmp_path / "invalid.pdf"
    file_path.write_text("This is not a valid PDF.", encoding="utf-8")

    with pytest.raises(PDFExtractionError):
        extract_pdf(file_path)
