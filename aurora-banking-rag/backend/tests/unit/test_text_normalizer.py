
import pytest

from app.ingestion.text_normalizer import (
    normalize_table_cell,
    normalize_text,
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("  Bonjour   monde  ", "Bonjour monde"),
        ("Ligne 1\r\nLigne 2", "Ligne 1\nLigne 2"),
        ("Ligne 1\n\n\n\nLigne 2", "Ligne 1\n\nLigne 2"),
        ("  Frais   de tenue  \n  de compte  ", "Frais de tenue\nde compte"),
        ("Épargne française", "Épargne française"),
        ("", ""),
    ],
)
def test_normalize_text(source: str, expected: str) -> None:
    assert normalize_text(source) == expected


def test_normalize_table_cell() -> None:
    assert normalize_table_cell("  Frais\n annuels   ") == "Frais annuels"


def test_normalize_table_cell_with_none() -> None:
    assert normalize_table_cell(None) == ""


def test_normalize_text_removes_control_characters() -> None:
    assert normalize_text("Bonjour\x00 monde") == "Bonjour monde"
