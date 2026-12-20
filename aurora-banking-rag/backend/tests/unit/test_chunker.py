
from app.ingestion.chunker import DocumentChunker
from app.ingestion.structure_detector import StructuredElement
from app.models.enums import ContentType


class FakeTokenizer:
    """Simple tokenizer for deterministic unit tests."""

    def encode(
        self,
        text: str,
        add_special_tokens: bool = False,
    ) -> list[int]:
        del add_special_tokens
        return [ord(char) for char in text]

    def decode(
        self,
        token_ids: list[int],
        skip_special_tokens: bool = True,
    ) -> str:
        del skip_special_tokens
        return "".join(chr(token_id) for token_id in token_ids)


def create_chunker(
    chunk_size: int = 10,
    chunk_overlap: int = 2,
) -> DocumentChunker:
    return DocumentChunker(
        tokenizer=FakeTokenizer(),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def test_rejects_invalid_chunk_size() -> None:
    try:
        create_chunker(chunk_size=0)
    except ValueError as exc:
        assert "chunk_size" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_rejects_overlap_greater_than_or_equal_to_chunk_size() -> None:
    try:
        create_chunker(chunk_size=10, chunk_overlap=10)
    except ValueError as exc:
        assert "chunk_overlap" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_keeps_short_text_in_one_chunk() -> None:
    chunker = create_chunker(chunk_size=30)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TEXT,
            content="Tarif du compte : 5 EUR",
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) == 1
    assert chunks[0].content == "Tarif du compte : 5 EUR"
    assert chunks[0].page_number == 1
    assert chunks[0].content_type == ContentType.TEXT


def test_splits_long_text_with_overlap() -> None:
    chunker = create_chunker(chunk_size=10, chunk_overlap=2)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TEXT,
            content="ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) == 3
    assert chunks[0].content == "ABCDEFGHIJ"
    assert chunks[1].content == "IJKLMNOPQR"
    assert chunks[2].content == "QRSTUVWXYZ"


def test_preserves_table_headers_when_splitting_rows() -> None:
    chunker = create_chunker(chunk_size=30, chunk_overlap=0)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TABLE,
            content=(
                "Formule | Tarif\n"
                "Essentiel | 1.50 EUR\n"
                "Confort | 6.00 EUR\n"
                "Premium | 17.50 EUR"
            ),
            metadata={
                "headers": ["Formule", "Tarif"],
                "rows": [
                    ["Essentiel", "1.50 EUR"],
                    ["Confort", "6.00 EUR"],
                    ["Premium", "17.50 EUR"],
                ],
            },
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.content.startswith("Formule | Tarif")
        assert chunk.content_type == ContentType.TABLE


def test_marks_oversized_table_rows() -> None:
    chunker = create_chunker(chunk_size=10, chunk_overlap=0)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TABLE,
            content="Description | Tarif",
            metadata={
                "headers": ["Description", "Tarif"],
                "rows": [
                    ["Service exceptionnel très détaillé", "100 EUR"],
                ],
            },
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) == 1
    assert chunks[0].metadata["oversized_row"] is True


def test_preserves_qa_content_type() -> None:
    chunker = create_chunker(chunk_size=60)

    elements = [
        StructuredElement(
            page_number=2,
            content_type=ContentType.QA,
            content="Question : Quel est le tarif ?\nRéponse : 5 EUR",
            metadata={"structure": "question_answer"},
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) == 1
    assert chunks[0].content_type == ContentType.QA
    assert chunks[0].content.startswith("Question :")
    assert chunks[0].metadata["structure"] == "question_answer"


def test_assigns_sequential_chunk_indexes() -> None:
    chunker = create_chunker(chunk_size=5, chunk_overlap=0)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TEXT,
            content="ABCDEFGHIJ",
        ),
        StructuredElement(
            page_number=2,
            content_type=ContentType.TEXT,
            content="KLMNOPQRST",
        ),
    ]

    chunks = chunker.chunk_elements(elements)

    assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2, 3]
    assert [chunk.page_number for chunk in chunks] == [1, 1, 2, 2]


def test_ignores_empty_elements() -> None:
    chunker = create_chunker()

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TEXT,
            content="   ",
        )
    ]

    assert chunker.chunk_elements(elements) == []

def test_preserves_section_metadata_when_splitting_table() -> None:
    chunker = create_chunker(chunk_size=30, chunk_overlap=0)

    elements = [
        StructuredElement(
            page_number=1,
            content_type=ContentType.TABLE,
            content="Compte | Tarif",
            metadata={
                "section_title": "1. Comptes",
                "headers": ["Compte", "Tarif"],
                "rows": [
                    ["Essentiel", "1.50 EUR"],
                    ["Confort", "6.00 EUR"],
                    ["Premium", "17.50 EUR"],
                ],
            },
        )
    ]

    chunks = chunker.chunk_elements(elements)

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.metadata["section_title"] == "1. Comptes"
        assert chunk.metadata["headers"] == ["Compte", "Tarif"]


def test_preserves_all_table_rows_when_splitting() -> None:
    chunker = create_chunker(chunk_size=30, chunk_overlap=0)

    rows = [
        ["Essentiel", "1.50 EUR"],
        ["Confort", "6.00 EUR"],
        ["Premium", "17.50 EUR"],
    ]

    element = StructuredElement(
        page_number=1,
        content_type=ContentType.TABLE,
        content="Compte | Tarif",
        metadata={
            "headers": ["Compte", "Tarif"],
            "rows": rows,
        },
    )

    chunks = chunker.chunk_elements([element])

    reconstructed_rows = [
        row
        for chunk in chunks
        for row in chunk.metadata["rows"]
    ]

    assert reconstructed_rows == rows
def test_adds_explicit_header_value_pairs_to_table_chunks() -> None:
    chunker = create_chunker(chunk_size=500, chunk_overlap=0)

    element = StructuredElement(
        page_number=1,
        content_type=ContentType.TABLE,
        content="Carte | Cotisation annuelle | Remarque",
        metadata={
            "headers": [
                "Carte",
                "Cotisation annuelle",
                "Remarque",
            ],
            "rows": [
                [
                    "Aurore Infinite (Visa Infinite)",
                    "310 EUR",
                    "Réservée aux clients Premium*",
                ],
            ],
        },
    )

    chunks = chunker.chunk_elements([element])

    assert len(chunks) == 1
    assert "Carte : Aurore Infinite (Visa Infinite)" in chunks[0].content
    assert "Cotisation annuelle : 310 EUR" in chunks[0].content
    assert "Remarque : Réservée aux clients Premium*" in chunks[0].content

def test_splits_table_into_one_chunk_per_row() -> None:
    chunker = create_chunker(chunk_size=500, chunk_overlap=0)

    element = StructuredElement(
        page_number=1,
        content_type=ContentType.TABLE,
        content="Carte | Cotisation annuelle",
        metadata={
            "headers": ["Carte", "Cotisation annuelle"],
            "rows": [
                ["Aurore Plus (Visa Premier)", "130 EUR"],
                ["Aurore Infinite (Visa Infinite)", "310 EUR"],
            ],
        },
    )

    chunks = chunker.chunk_elements([element])

    assert len(chunks) == 2

    assert "Aurore Plus (Visa Premier)" in chunks[0].content
    assert "130 EUR" in chunks[0].content

    assert "Aurore Infinite (Visa Infinite)" in chunks[1].content
    assert "310 EUR" in chunks[1].content



def test_assigns_section_title_per_table_row() -> None:
    chunker = create_chunker(chunk_size=500, chunk_overlap=0)

    element = StructuredElement(
        page_number=2,
        content_type=ContentType.TABLE,
        content="Service | Tarif",
        metadata={
            "section_title": "5. Incidents de paiement",
            "headers": ["Service", "Tarif"],
            "rows": [
                ["Rejet de chèque", "30 EUR"],
                ["6. Services divers", ""],
                ["Relevé numérique", "Gratuit"],
            ],
            "row_section_titles": [
                "5. Incidents de paiement",
                "6. Services divers",
                "6. Services divers",
            ],
        },
    )

    chunks = chunker.chunk_elements([element])

    assert len(chunks) == 3
    assert chunks[0].metadata["section_title"] == "5. Incidents de paiement"
    assert chunks[1].metadata["section_title"] == "6. Services divers"
    assert chunks[2].metadata["section_title"] == "6. Services divers"

def test_preserves_section_changes_inside_table_rows() -> None:
    chunker = create_chunker(chunk_size=500, chunk_overlap=0)

    element = StructuredElement(
        page_number=2,
        content_type=ContentType.TABLE,
        content="Opération | Tarif",
        metadata={
            "section_title": "5. Incidents de paiement",
            "headers": ["Opération", "", "Tarif"],
            "rows": [
                ["Rejet de prélèvement", "", "20 EUR"],
                ["6. Services divers", "", ""],
                ["Relevé de compte numérique", "", "Gratuit"],
            ],
            "row_section_titles": [
                "5. Incidents de paiement",
                "6. Services divers",
                "6. Services divers",
            ],
        },
    )

    chunks = chunker.chunk_elements([element])

    assert len(chunks) == 3
    assert [
        chunk.metadata["section_title"]
        for chunk in chunks
    ] == [
        "5. Incidents de paiement",
        "6. Services divers",
        "6. Services divers",
    ]