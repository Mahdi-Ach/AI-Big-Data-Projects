import pytest

from app.ingestion.chunker import (
    TextChunk,
    chunk_extracted_pdf,
)
from app.ingestion.pdf_extractor import ExtractedPage, ExtractedPDF


class FakeTokenizer:
    """Tokenizer simplifié pour tester la logique sans télécharger de modèle."""

    def encode(
        self,
        text: str,
        *,
        add_special_tokens: bool = True,
    ) -> list[int]:
        return [ord(char) for char in text]

    def decode(
        self,
        token_ids: list[int],
        *,
        skip_special_tokens: bool = True,
        clean_up_tokenization_spaces: bool = True,
    ) -> str:
        return "".join(chr(token) for token in token_ids)


@pytest.fixture
def tokenizer() -> FakeTokenizer:
    return FakeTokenizer()


@pytest.fixture
def sample_pdf() -> ExtractedPDF:
    return ExtractedPDF(
        filename="sample.pdf",
        page_count=2,
        metadata={},
        pages=[
            ExtractedPage(page_number=1, text="A" * 650),
            ExtractedPage(page_number=2, text="B" * 450),
        ],
    )


def test_chunker_returns_text_chunks(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
) -> None:
    chunks = chunk_extracted_pdf(
        sample_pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert all(isinstance(chunk, TextChunk) for chunk in chunks)
    assert len(chunks) == 3


def test_chunker_respects_maximum_token_count(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
) -> None:
    chunks = chunk_extracted_pdf(
        sample_pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert all(chunk.token_count <= 500 for chunk in chunks)


def test_chunker_preserves_page_numbers(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
) -> None:
    chunks = chunk_extracted_pdf(
        sample_pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert [chunk.page_number for chunk in chunks] == [1, 1, 2]


def test_chunker_uses_global_sequential_indexes(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
) -> None:
    chunks = chunk_extracted_pdf(
        sample_pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2]


def test_chunker_preserves_overlap(
    tokenizer: FakeTokenizer,
) -> None:
    pdf = ExtractedPDF(
        filename="overlap.pdf",
        page_count=1,
        metadata={},
        pages=[ExtractedPage(page_number=1, text="A" * 600)],
    )

    chunks = chunk_extracted_pdf(
        pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert chunks[0].content[-100:] == chunks[1].content[:100]


def test_chunker_does_not_mix_pages(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
) -> None:
    chunks = chunk_extracted_pdf(
        sample_pdf,
        tokenizer,
        chunk_size=500,
        chunk_overlap=100,
    )

    assert all(
        set(chunk.content) == {"A"} if chunk.page_number == 1 else set(chunk.content) == {"B"}
        for chunk in chunks
    )


def test_chunker_skips_empty_pages(
    tokenizer: FakeTokenizer,
) -> None:
    pdf = ExtractedPDF(
        filename="empty.pdf",
        page_count=2,
        metadata={},
        pages=[
            ExtractedPage(page_number=1, text=""),
            ExtractedPage(page_number=2, text="B" * 100),
        ],
    )

    chunks = chunk_extracted_pdf(pdf, tokenizer)

    assert len(chunks) == 1
    assert chunks[0].page_number == 2


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [
        (0, 0),
        (-1, 0),
        (100, -1),
        (100, 100),
        (100, 150),
    ],
)
def test_chunker_rejects_invalid_parameters(
    tokenizer: FakeTokenizer,
    sample_pdf: ExtractedPDF,
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    with pytest.raises(ValueError):
        chunk_extracted_pdf(
            sample_pdf,
            tokenizer,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
