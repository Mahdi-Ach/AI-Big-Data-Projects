import re


def clean_text(text: str) -> str:
    """
    Clean extracted text while preserving its content.
    """

    if not text:
        return ""

    # Normalize line breaks and whitespace
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove empty lines and normalize line spacing
    lines = [
        line.strip()
        for line in text.split("\n")
        if line.strip()
    ]

    return "\n".join(lines)


def clean_cell(cell: str | None) -> str:
    """
    Normalize a table cell.
    """

    if cell is None:
        return ""

    # Merge line breaks inside a cell
    cell = cell.replace("\n", " ")

    # Normalize whitespace
    cell = re.sub(r"\s+", " ", cell)

    return cell.strip()


def clean_table(table: dict) -> dict:
    """
    Clean all cells of an extracted table.
    """

    cleaned_rows = []

    for row in table["data"]:
        cleaned_row = [
            clean_cell(cell)
            for cell in row
        ]

        cleaned_rows.append(cleaned_row)

    return {
        "table_number": table["table_number"],
        "row_count": len(cleaned_rows),
        "column_count": table["column_count"],
        "data": cleaned_rows
    }


def clean_pages(pages: list[dict]) -> list[dict]:
    """
    Clean extracted pages while preserving their structure.
    """

    cleaned_pages = []

    for page in pages:

        cleaned_page = {
            "page_number": page["page_number"],
            "text": clean_text(page["text"]),
            "tables": [
                clean_table(table)
                for table in page["tables"]
            ]
        }

        cleaned_pages.append(cleaned_page)

    return cleaned_pages
