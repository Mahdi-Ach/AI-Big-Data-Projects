
import re


def extract_sections(text: str) -> list[str]:
    """Extrait les titres numérotés des sections d'une page."""

    pattern = r"^\s*\d+\.\s+.+$"

    return [
        line.strip()
        for line in text.splitlines()
        if re.match(pattern, line.strip())
    ]


def normalize_pages(
    pages: list[dict],
    document_name: str,
    document_metadata: dict | None = None
) -> list[dict]:

    normalized_items = []
    document_metadata = document_metadata or {}

    for page in pages:
        page_number = page["page_number"]
        text = page["text"].strip()
        tables = page["tables"]

        sections = extract_sections(text)

        # 1. Normalisation du texte
        if text:
            normalized_items.append({
                "document_name": document_name,
                "page_number": page_number,
                "content_type": "text",
                "content": text,
                "metadata": {
                    **document_metadata,
                    "source": document_name,
                    "page": page_number,
                    "sections": sections
                }
            })

        # 2. Normalisation des tableaux
        for index, table in enumerate(tables):

            section = None

            if len(sections) == len(tables):
                section = sections[index]

            normalized_items.append({
                "document_name": document_name,
                "page_number": page_number,
                "content_type": "table",
                "content": table["data"],
                "metadata": {
                    **document_metadata,
                    "source": document_name,
                    "page": page_number,
                    "table_number": table["table_number"],
                    "section": section,
                    "row_count": table["row_count"],
                    "column_count": table["column_count"]
                }
            })

    return normalized_items
