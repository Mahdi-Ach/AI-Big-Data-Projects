from dataclasses import dataclass
from typing import Protocol

from app.ingestion.pdf_extractor import ExtractedPDF


class TokenizerProtocol(Protocol):
    """Interface minimale attendue du tokenizer Hugging Face."""

    def encode(
        self,
        text: str,
        *,
        add_special_tokens: bool = True,
    ) -> list[int]: ...

    def decode(
        self,
        token_ids: list[int],
        *,
        skip_special_tokens: bool = True,
        clean_up_tokenization_spaces: bool = True,
    ) -> str: ...


@dataclass(frozen=True)
class TextChunk:
    """Un morceau de texte extrait d'une page."""

    chunk_index: int
    content: str
    page_number: int
    token_count: int


def chunk_extracted_pdf(
    pdf: ExtractedPDF,
    tokenizer: TokenizerProtocol,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[TextChunk]:
    """
    Découpe un PDF normalisé en chunks indépendants par page.

    Les indices sont globaux au document. Le chevauchement
    s'applique uniquement entre les chunks d'une même page.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative.")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    chunks: list[TextChunk] = []
    step = chunk_size - chunk_overlap

    for page in pdf.pages:
        if not page.text.strip():
            continue

        token_ids = tokenizer.encode(
            page.text,
            add_special_tokens=False,
        )

        for start in range(0, len(token_ids), step):
            end = min(start + chunk_size, len(token_ids))
            window = token_ids[start:end]

            content = tokenizer.decode(
                window,
                skip_special_tokens=True,
                clean_up_tokenization_spaces=False,
            ).strip()

            if content:
                chunks.append(
                    TextChunk(
                        chunk_index=len(chunks),
                        content=content,
                        page_number=page.page_number,
                        token_count=len(window),
                    )
                )

            if end == len(token_ids):
                break

    return chunks
