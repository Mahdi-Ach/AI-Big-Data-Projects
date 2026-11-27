import pymupdf
from pathlib import Path


def extract_pdf(pdf_path: str) -> list[dict]:
    """
    Extract non-table text and structured tables from a PDF.
    """

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    extracted_pages = []

    with pymupdf.open(path) as document:

        if document.is_encrypted:
            raise ValueError("Encrypted PDF files are not supported.")

        for page_number, page in enumerate(document, start=1):

            # Detect and extract tables
            table_finder = page.find_tables()

            tables = []
            table_areas = []

            for table_index, table in enumerate(
                table_finder.tables,
                start=1
            ):
                rows = table.extract()

                tables.append({
                    "table_number": table_index,
                    "row_count": len(rows),
                    "column_count": table.col_count,
                    "data": rows
                })

                table_areas.append(pymupdf.Rect(table.bbox))

            # Extract text blocks outside table areas
            text_blocks = []

            for block in page.get_text("blocks"):

                x0, y0, x1, y1, block_text = block[:5]

                # Ignore non-text blocks
                if len(block) > 6 and block[6] != 0:
                    continue

                block_rect = pymupdf.Rect(x0, y0, x1, y1)

                # Skip blocks intersecting detected tables
                if any(
                    block_rect.intersects(area)
                    for area in table_areas
                ):
                    continue

                if block_text.strip():
                    text_blocks.append(block_text.strip())

            extracted_pages.append({
                "page_number": page_number,
                "text": "\n".join(text_blocks),
                "tables": tables
            })

    return extracted_pages
