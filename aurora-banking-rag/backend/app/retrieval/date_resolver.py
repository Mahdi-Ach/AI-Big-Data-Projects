
import re
from datetime import date

YEAR_PATTERN = re.compile(r"\b(20\d{2})\b")


def resolve_reference_period(
    question: str,
) -> tuple[date, date] | None:
    """Extract all requested years and return their full date range."""

    years = [
        int(year)
        for year in YEAR_PATTERN.findall(question)
    ]

    if not years:
        return None

    return (
        date(min(years), 1, 1),
        date(max(years), 12, 31),
    )
