
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from app.ingestion.text_normalizer import (
    normalize_table_cell,
    normalize_text,
)


@dataclass(frozen=True)
class ExtractedTextBlock:
    """A normalized text block with its position on the PDF page."""

    bbox: tuple[float, float, float, float]
    text: str


@dataclass(frozen=True)
class ExtractedTable:
    """A table extracted from a PDF page."""

    page_number: int
    bbox: tuple[float, float, float, float]
    headers: list[str]
    rows: list[list[str]]


@dataclass(frozen=True)
class ExtractedPage:
    """Content extracted from a single PDF page."""

    page_number: int
    text: str
    tables: list[ExtractedTable]
    text_blocks: list[ExtractedTextBlock] = field(default_factory=list)


def _extract_text_blocks_outside_tables(
    page: pymupdf.Page,
    table_bboxes: list[tuple[float, float, float, float]],
) -> list[ExtractedTextBlock]:
    """Extract positioned text blocks outside detected table areas."""
    text_blocks = []

    for block in page.get_text("blocks"):
        block_bbox = pymupdf.Rect(block[:4])
        block_type = block[6]
        block_text = normalize_text(str(block[4]))

        if block_type != 0 or not block_text:
            continue

        overlaps_table = any(
            block_bbox.intersects(pymupdf.Rect(table_bbox))
            for table_bbox in table_bboxes
        )

        if overlaps_table:
            continue

        text_blocks.append(
            ExtractedTextBlock(
                bbox=(
                    block_bbox.x0,
                    block_bbox.y0,
                    block_bbox.x1,
                    block_bbox.y1,
                ),
                text=block_text,
            )
        )

    return sorted(
        text_blocks,
        key=lambda item: (item.bbox[1], item.bbox[0]),
    )


def extract_pdf(file_path: str | Path) -> list[ExtractedPage]:
    """Extract and normalize text blocks and tables from a PDF."""
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    extracted_pages = []

    with pymupdf.open(path) as document:
        if document.is_encrypted:
            raise ValueError("Encrypted PDF files are not supported.")

        if len(document) == 0:
            raise ValueError("PDF contains no pages.")

        for page_number, page in enumerate(document, start=1):
            extracted_tables = []

            for table in page.find_tables().tables:
                extracted_rows = table.extract()

                if not extracted_rows:
                    continue

                headers = [
                    normalize_table_cell(cell)
                    for cell in extracted_rows[0]
                ]

                rows = [
                    [
                        normalize_table_cell(cell)
                        for cell in row
                    ]
                    for row in extracted_rows[1:]
                ]

                extracted_tables.append(
                    ExtractedTable(
                        page_number=page_number,
                        bbox=(
                            table.bbox[0],
                            table.bbox[1],
                            table.bbox[2],
                            table.bbox[3],
                        ),
                        headers=headers,
                        rows=rows,
                    )
                )

            table_bboxes = [
                table.bbox for table in extracted_tables
            ]

            text_blocks = _extract_text_blocks_outside_tables(
                page,
                table_bboxes,
            )

            text = normalize_text(
                "\n".join(
                    block.text for block in text_blocks
                )
            )

            if not text and not extracted_tables:
                raise ValueError(
                    "PDF contains no extractable content."
                )

            extracted_pages.append(
                ExtractedPage(
                    page_number=page_number,
                    text=text,
                    tables=extracted_tables,
                    text_blocks=text_blocks,
                )
            )

    return extracted_pages
