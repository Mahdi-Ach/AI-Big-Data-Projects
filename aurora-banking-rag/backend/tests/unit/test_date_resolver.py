from datetime import date

import pytest

from app.retrieval.date_resolver import resolve_reference_period


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "Quels sont les frais en 2025 ?",
            (date(2025, 1, 1), date(2025, 12, 31)),
        ),
        (
            "Tarifs applicables en 2026",
            (date(2026, 1, 1), date(2026, 12, 31)),
        ),
        (
            "Quel est le tarif de la carte Visa ?",
            None,
        ),
        (
            "Quelle est la différence entre les tarifs 2025 et 2026 ?",
            (date(2025, 1, 1), date(2026, 12, 31)),
        ),
        (
            "Document version 2025",
            (date(2025, 1, 1), date(2025, 12, 31)),
        ),
    ],
)
def test_resolve_reference_period(
    question: str,
    expected: tuple[date, date] | None,
) -> None:
    assert resolve_reference_period(question) == expected
