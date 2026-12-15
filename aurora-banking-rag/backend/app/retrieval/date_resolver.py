import re
from datetime import date

YEAR_PATTERN = re.compile(r"\b(20\d{2})\b")


def resolve_reference_period(
    question: str,
) -> tuple[date, date] | None:
    """Extract the requested year and return its full date range."""

    match = YEAR_PATTERN.search(question)

    if match is None:
        return None

    year = int(match.group(1))

    return date(year, 1, 1), date(year, 12, 31)
