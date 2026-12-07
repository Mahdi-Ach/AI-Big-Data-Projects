from pathlib import Path

import pymupdf
import pytest

from app.ingestion.pdf_extractor import extract_pdf
from app.ingestion.text_normalizer import normalize_extracted_pdf, normalize_text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("", ""),
        ("   ", ""),
        ("Compte Essentiel", "Compte Essentiel"),
        (
            "Compte   Essentiel\t\tPremium",
            "Compte Essentiel Premium",
        ),
        (
            "Cotisation mensuelle :   1,50 €",
            "Cotisation mensuelle : 1,50 €",
        ),
        (
            "Taux :  2,5 %\nDurée :  12 mois",
            "Taux : 2,5 %\nDurée : 12 mois",
        ),
        (
            "Compte Essentiel\n\n\n\nCarte bancaire",
            "Compte Essentiel\n\nCarte bancaire",
        ),
        (
            "Ligne 1\r\nLigne 2\rLigne 3",
            "Ligne 1\nLigne 2\nLigne 3",
        ),
        (
            "Tarif\u00a0mensuel : 1,50\u00a0€",
            "Tarif mensuel : 1,50 €",
        ),
        (
            "Épargne et intérêts : 2,5 %",
            "Épargne et intérêts : 2,5 %",
        ),
        (
            "Ligne 1\nLigne 2\nLigne 3",
            "Ligne 1\nLigne 2\nLigne 3",
        ),
    ],
)
def test_normalize_text(source: str, expected: str) -> None:
    assert normalize_text(source) == expected


def test_normalize_text_preserves_table_lines() -> None:
    source = "Service       Tarif\nCompte Essentiel    1,50 €\nCarte bancaire      Gratuit"

    expected = "Service Tarif\nCompte Essentiel 1,50 €\nCarte bancaire Gratuit"

    assert normalize_text(source) == expected


def test_normalize_text_preserves_unicode_composition() -> None:
    # Le caractère é peut être représenté par un seul caractère
    # ou par e + accent aigu combiné.
    source = "Cafe\u0301"
    expected = "Café"

    assert normalize_text(source) == expected


def test_normalize_extracted_pdf_preserves_original(tmp_path: Path) -> None:
    file_path = tmp_path / "bank_document.pdf"

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text(
            (72, 72),
            "Compte   Essentiel\nCotisation :   1,50 EUR",
        )
        document.save(file_path)

    original = extract_pdf(file_path)
    normalized = normalize_extracted_pdf(original)

    assert original.pages[0].text == ("Compte   Essentiel\nCotisation :   1,50 EUR")
    assert normalized.pages[0].text == ("Compte Essentiel\nCotisation : 1,50 EUR")


def test_normalize_extracted_pdf_preserves_metadata_and_page_numbers(
    tmp_path: Path,
) -> None:
    file_path = tmp_path / "multi_page.pdf"

    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "Première page")
        document.new_page().insert_text((72, 72), "Deuxième page")
        document.save(file_path)

    original = extract_pdf(file_path)
    normalized = normalize_extracted_pdf(original)

    assert normalized.filename == original.filename
    assert normalized.page_count == original.page_count
    assert normalized.metadata == original.metadata
    assert [page.page_number for page in normalized.pages] == [1, 2]
