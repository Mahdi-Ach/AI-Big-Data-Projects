
import re
from dataclasses import dataclass, field

from app.ingestion.pdf_extractor import (
    ExtractedPage,
    ExtractedTable,
    ExtractedTextBlock,
)
from app.models.enums import ContentType


@dataclass(frozen=True)
class StructuredElement:
    page_number: int
    content_type: ContentType
    content: str
    metadata: dict[str, object] = field(default_factory=dict)


QUESTION_PATTERN = re.compile(
    r"^(?:question\s*[:：]|q\s*[:：]|"
    r"pourquoi\b|comment\b|quand\b|"
    r"quel(?:le)?s?\b|qu['’]est-ce\b)",
    re.IGNORECASE,
)

ANSWER_PATTERN = re.compile(
    r"^(?:réponse\s*[:：]|reponse\s*[:：]|"
    r"r\s*[:：]|answer\s*[:：])",
    re.IGNORECASE,
)

SECTION_HEADING_PATTERN = re.compile(
    r"^\s*\d+(?:\.\d+)*\.?\s+\S"
)

FOOTNOTE_PATTERN = re.compile(
    r"^\s*([*†‡§]|\d+[.)])\s+(.+)$"
)


def _format_table(table: ExtractedTable) -> str:
    """Convert a table into a readable textual representation."""
    lines = ["Tableau :"]

    if table.headers:
        lines.append("En-têtes : " + " | ".join(table.headers))

    for row_index, row in enumerate(table.rows, start=1):
        lines.append(f"Ligne {row_index} :")

        if table.headers:
            for header, value in zip(table.headers, row, strict=False):
                lines.append(f"- {header} : {value}")
        else:
            lines.append("- " + " | ".join(row))

    return "\n".join(lines)


def _detect_qa(text: str, page_number: int) -> list[StructuredElement]:
    """Detect explicitly labeled question-answer pairs."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    elements = []
    index = 0

    while index < len(lines):
        question = lines[index]

        if not QUESTION_PATTERN.match(question):
            index += 1
            continue

        if index + 1 >= len(lines):
            index += 1
            continue

        answer = lines[index + 1]

        if not ANSWER_PATTERN.match(answer):
            index += 1
            continue

        answer_content = ANSWER_PATTERN.sub("", answer).strip()
        question_content = QUESTION_PATTERN.sub("", question).strip()

        if question_content and answer_content:
            elements.append(
                StructuredElement(
                    page_number=page_number,
                    content_type=ContentType.QA,
                    content=(
                        f"Question : {question_content}\n"
                        f"Réponse : {answer_content}"
                    ),
                    metadata={"structure": "question_answer"},
                )
            )
            index += 2
        else:
            index += 1

    return elements


def _is_section_heading(text: str) -> bool:
    """Identify numbered section headings."""
    normalized = text.strip()

    return bool(
        normalized
        and len(normalized) <= 120
        and SECTION_HEADING_PATTERN.match(normalized)
    )


def _get_section_title(
    table: ExtractedTable,
    text_blocks: list[ExtractedTextBlock],
) -> str | None:
    """Find the closest numbered heading preceding a table."""
    preceding_headings = [
        block
        for block in text_blocks
        if block.bbox[3] <= table.bbox[1]
        and _is_section_heading(block.text)
    ]

    if not preceding_headings:
        return None

    closest_heading = max(
        preceding_headings,
        key=lambda block: block.bbox[3],
    )

    return closest_heading.text

def _get_table_footnotes(
    table: ExtractedTable,
    text_blocks: list[ExtractedTextBlock],
) -> list[dict[str, str]]:
    """Find footnotes explicitly referenced by rows in a table."""
    table_text = " ".join(
        [
            *table.headers,
            *(value for row in table.rows for value in row),
        ]
    )

    footnotes: list[dict[str, str]] = []

    for block in text_blocks:
        text = block.text.strip()

        # Ignore numbered section headings.
        if SECTION_HEADING_PATTERN.match(text):
            continue

        match = FOOTNOTE_PATTERN.match(text)

        if not match:
            continue

        marker, note_text = match.groups()

        if marker in {"*", "†", "‡", "§"}:
            if marker not in table_text:
                continue
            
        elif not re.search(
            rf"(?<!\d){re.escape(marker)}(?!\d)",
            table_text,
        ):
            continue

        if block.bbox[1] < table.bbox[3]:
            continue

        footnotes.append(
            {
                "marker": marker,
                "text": note_text.strip(),
            }
        )

    return footnotes

def detect_page_structure(
    page: ExtractedPage,
) -> list[StructuredElement]:
    """Detect and order text, tables and QA structures on a PDF page."""
    elements_with_position: list[
        tuple[float, float, StructuredElement]
    ] = []

    text_blocks = page.text_blocks

    # Compatibility with ExtractedPage objects created before text blocks
    # were introduced.
    if not text_blocks and page.text.strip():
        text_blocks = [
            ExtractedTextBlock(
                bbox=(0.0, 0.0, 0.0, 0.0),
                text=page.text,
            )
        ]

    for block in text_blocks:
        if not block.text.strip():
            continue

        y_position = block.bbox[1]
        x_position = block.bbox[0]

        text_element = StructuredElement(
            page_number=page.page_number,
            content_type=ContentType.TEXT,
            content=block.text,
            metadata={
                "structure": (
                    "section_heading"
                    if _is_section_heading(block.text)
                    else "paragraph"
                ),
            },
        )

        elements_with_position.append(
            (y_position, x_position, text_element)
        )

        for qa_element in _detect_qa(block.text, page.page_number):
            elements_with_position.append(
                (y_position, x_position, qa_element)
            )

    for table_index, table in enumerate(page.tables):
        table_content = _format_table(table)

        if not table_content.strip():
            continue

        metadata: dict[str, object] = {
            "table_index": table_index,
            "headers": table.headers,
            "rows": table.rows,
            "bbox": list(table.bbox),
        }
        metadata["footnotes"] = _get_table_footnotes(
            table,
            text_blocks,
        )
        section_title = _get_section_title(table, text_blocks)

        if section_title is not None:
            metadata["section_title"] = section_title

        # A single PDF table can contain several numbered sections.
        # Track the active section independently for each row.
        current_table_section = section_title
        row_section_titles: list[str | None] = []

        for row in table.rows:
            first_value = next(
                (
                    str(value).strip()
                    for value in row
                    if str(value).strip()
                ),
                "",
            )

            if _is_section_heading(first_value):
                current_table_section = first_value

            row_section_titles.append(current_table_section)

        metadata["row_section_titles"] = row_section_titles

        table_element = StructuredElement(
            page_number=page.page_number,
            content_type=ContentType.TABLE,
            content=table_content,
            metadata=metadata,
        )

        elements_with_position.append(
            (
                table.bbox[1],
                table.bbox[0],
                table_element,
            )
        )

    elements_with_position.sort(
        key=lambda item: (item[0], item[1])
    )

    structured_elements: list[StructuredElement] = []
    current_section: str | None = None

    for _, _, element in elements_with_position:
        metadata = dict(element.metadata)

        is_heading = (
            element.content_type == ContentType.TEXT
            and metadata.get("structure") == "section_heading"
        )

        if is_heading:
            current_section = element.content.strip()

        if current_section is not None:
            metadata.setdefault("section_title", current_section)

        structured_elements.append(
            StructuredElement(
                page_number=element.page_number,
                content_type=element.content_type,
                content=element.content,
                metadata=metadata,
            )
        )

    return structured_elements

