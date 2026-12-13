
import re
import unicodedata


def normalize_text(text: str) -> str:
    """Normalize extracted PDF text while preserving its meaning."""
    if not text:
        return ""

    text = unicodedata.normalize("NFC", text)

    # Remove invisible control characters except line breaks and tabs.
    text = "".join(
        char
        for char in text
        if unicodedata.category(char) != "Cc" or char in "\n\t"
    )

    # Normalize line endings and horizontal whitespace.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[^\S\n]+", " ", text)

    # Remove spaces around line breaks.
    text = re.sub(r" *\n *", "\n", text)

    # Collapse excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def normalize_table_cell(value: str | None) -> str:
    """Normalize a single extracted table cell."""
    if value is None:
        return ""

    return re.sub(r"\s+", " ", normalize_text(value)).strip()
