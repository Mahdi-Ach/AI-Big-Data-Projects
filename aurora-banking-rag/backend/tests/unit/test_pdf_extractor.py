
import pymupdf
import pytest

from app.ingestion.pdf_extractor import extract_pdf


def create_test_pdf(path) -> None:
    """Create a two-page PDF containing sample text."""
    document = pymupdf.open()

    first_page = document.new_page()
    first_page.insert_text((72, 72), "Banking document - Page 1")

    second_page = document.new_page()
    second_page.insert_text((72, 72), "Banking document - Page 2")

    document.save(path)
    document.close()


def test_extract_pdf_returns_text_and_page_numbers(tmp_path) -> None:
    pdf_path = tmp_path / "banking.pdf"
    create_test_pdf(pdf_path)

    pages = extract_pdf(pdf_path)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert pages[1].page_number == 2
    assert "Banking document - Page 1" in pages[0].text
    assert "Banking document - Page 2" in pages[1].text
    assert pages[0].tables == []
    assert pages[1].tables == []


def test_extract_pdf_rejects_missing_file(tmp_path) -> None:
    pdf_path = tmp_path / "missing.pdf"

    with pytest.raises(FileNotFoundError):
        extract_pdf(pdf_path)


def test_extract_pdf_rejects_non_pdf_file(tmp_path) -> None:
    file_path = tmp_path / "document.txt"
    file_path.write_text("Not a PDF", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF files"):
        extract_pdf(file_path)



def test_extract_pdf_rejects_empty_pdf(tmp_path) -> None:
    pdf_path = tmp_path / "empty.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    with pytest.raises(ValueError, match="PDF contains no extractable content"):
        extract_pdf(pdf_path)


def test_extract_pdf_normalizes_extracted_text(tmp_path) -> None:
    pdf_path = tmp_path / "normalization.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "Frais    de tenue   de compte",
    )
    document.save(pdf_path)
    document.close()

    pages = extract_pdf(pdf_path)

    assert pages[0].text == "Frais de tenue de compte"



def test_extract_text_blocks_outside_tables_excludes_overlapping_blocks(
    tmp_path,
) -> None:
    from app.ingestion.pdf_extractor import (
        _extract_text_blocks_outside_tables,
    )

    pdf_path = tmp_path / "table_overlap.pdf"

    document = pymupdf.open()
    page = document.new_page()

    page.insert_text((72, 72), "Text outside table")
    page.insert_text((72, 150), "Text inside table")

    document.save(pdf_path)
    document.close()

    with pymupdf.open(pdf_path) as document:
        page = document[0]

        blocks = _extract_text_blocks_outside_tables(
            page,
            [(60, 130, 250, 170)],
        )

    assert len(blocks) == 1
    assert blocks[0].text == "Text outside table"
    assert len(blocks[0].bbox) == 4
