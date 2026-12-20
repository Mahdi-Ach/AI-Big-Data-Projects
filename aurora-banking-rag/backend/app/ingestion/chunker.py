
from dataclasses import dataclass, field
from typing import Any, Protocol

from transformers import AutoTokenizer

from app.core.config import settings
from app.ingestion.structure_detector import StructuredElement
from app.models.enums import ContentType


class TokenizerProtocol(Protocol):
    """Interface required by the document chunker."""

    def encode(
        self,
        text: str,
        add_special_tokens: bool = True,
    ) -> list[int]: ...

    def decode(
        self,
        token_ids: list[int],
        skip_special_tokens: bool = True,
    ) -> str: ...
@dataclass(frozen=True)
class IngestionChunk:
    """A content chunk ready for embedding and database persistence."""

    page_number: int
    chunk_index: int
    content_type: ContentType
    content: str
    token_count: int
    metadata: dict[str, Any] = field(default_factory=dict)


class DocumentChunker:
    """Split structured PDF content into embedding-ready chunks."""

    def __init__(
        self,
        tokenizer: TokenizerProtocol | None = None,
        chunk_size: int = settings.chunk_size,
        chunk_overlap: int = settings.chunk_overlap,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero.")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative.")

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")

        self.tokenizer = tokenizer or AutoTokenizer.from_pretrained(
            settings.embedding_model
        )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _count_tokens(self, text: str) -> int:
        return len(
            self.tokenizer.encode(
                text,
                add_special_tokens=False,
            )
        )

    def _split_text(self, text: str) -> list[str]:
        token_ids = self.tokenizer.encode(
            text,
            add_special_tokens=False,
        )

        if len(token_ids) <= self.chunk_size:
            return [text]

        chunks = []
        start = 0

        while start < len(token_ids):
            end = min(start + self.chunk_size, len(token_ids))
            chunk_token_ids = token_ids[start:end]

            decoded = self.tokenizer.decode(
                chunk_token_ids,
                skip_special_tokens=True,
            )

            chunk_text = str(decoded).strip()

            if chunk_text:
                chunks.append(chunk_text)

            if end == len(token_ids):
                break

            start = end - self.chunk_overlap

        return chunks



    def _split_table(
        self,
        element: StructuredElement,
    ) -> list[tuple[str, dict[str, Any]]]:
        headers = element.metadata.get("headers", [])
        rows = element.metadata.get("rows", [])

        if (
            not isinstance(headers, list)
            or not all(isinstance(value, str) for value in headers)
            or not isinstance(rows, list)
        ):
            return [(element.content, dict(element.metadata))]

        header_values = headers
        header_text = " | ".join(header_values)

        chunks: list[tuple[str, dict[str, Any]]] = []

        row_section_titles = element.metadata.get("row_section_titles", [])

        for row_index, row in enumerate(rows):
            if not isinstance(row, list):
                continue

            normalized_row = [str(value) for value in row]

            lines = [header_text] if header_text else []

            if len(normalized_row) == len(header_values) and header_values:
                structured_row = "\n".join(
                    f"{header} : {value}"
                    for header, value in zip(header_values, normalized_row, strict=False)
                    if header.strip()
                )
                lines.append(structured_row)
            else:
                lines.append(" | ".join(normalized_row))

            content = "\n".join(lines)

            metadata = {
                **element.metadata,
                "rows": [normalized_row.copy()],
            }

            if (
                isinstance(row_section_titles, list)
                and row_index < len(row_section_titles)
                and isinstance(row_section_titles[row_index], str)
            ):
                metadata["section_title"] = row_section_titles[row_index]

            if self._count_tokens(content) > self.chunk_size:
                metadata["oversized_row"] = True

            chunks.append((content, metadata))

        if not chunks and header_text:
            chunks.append((header_text, dict(element.metadata)))

        return chunks



    def chunk_elements(
        self,
        elements: list[StructuredElement],
    ) -> list[IngestionChunk]:
        """Convert structured elements into ordered chunks."""
        chunks: list[IngestionChunk] = []

        for element in elements:
            if not element.content.strip():
                continue

            if element.content_type == ContentType.TABLE:
                content_parts = self._split_table(element)
            else:
                content_parts = [
                    (part, dict(element.metadata))
                    for part in self._split_text(element.content)
                ]

            for content, metadata in content_parts:
                if not content.strip():
                    continue

                chunks.append(
                    IngestionChunk(
                        page_number=element.page_number,
                        chunk_index=len(chunks),
                        content_type=element.content_type,
                        content=content,
                        token_count=self._count_tokens(content),
                        metadata=metadata,
                    )
                )

        return chunks
