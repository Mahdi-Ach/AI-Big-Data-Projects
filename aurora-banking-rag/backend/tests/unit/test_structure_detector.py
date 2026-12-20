

from app.ingestion.pdf_extractor import (
    ExtractedPage,
    ExtractedTable,
    ExtractedTextBlock,
)
from app.ingestion.structure_detector import detect_page_structure
from app.models.enums import ContentType


def test_detect_text_structure() -> None:
    page = ExtractedPage(
        page_number=1,
        text="Les frais de tenue de compte sont gratuits.",
        tables=[],
    )

    elements = detect_page_structure(page)

    assert len(elements) == 1
    assert elements[0].content_type == ContentType.TEXT
    assert "frais de tenue" in elements[0].content


def test_detect_table_structure() -> None:
    table = ExtractedTable(
        page_number=1,
        bbox=(10.0, 20.0, 300.0, 200.0),
        headers=["Offre", "Tarif"],
        rows=[["Essentiel", "1,50 EUR"]],
    )
    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[table],
    )

    elements = detect_page_structure(page)

    assert len(elements) == 1
    assert elements[0].content_type == ContentType.TABLE
    assert "Offre : Essentiel" in elements[0].content
    assert "Tarif : 1,50 EUR" in elements[0].content
    assert elements[0].metadata["table_index"] == 0


def test_detect_question_answer_structure() -> None:
    page = ExtractedPage(
        page_number=1,
        text=(
            "Question : Quels sont les frais ?\n"
            "Réponse : Les frais sont gratuits."
        ),
        tables=[],
    )

    elements = detect_page_structure(page)

    qa_elements = [
        element
        for element in elements
        if element.content_type == ContentType.QA
    ]

    assert len(qa_elements) == 1
    assert "Quels sont les frais ?" in qa_elements[0].content
    assert "Les frais sont gratuits." in qa_elements[0].content


def test_detect_mixed_structures() -> None:
    table = ExtractedTable(
        page_number=2,
        bbox=(10.0, 20.0, 300.0, 200.0),
        headers=["Service", "Prix"],
        rows=[["Carte Visa", "42 EUR"]],
    )
    page = ExtractedPage(
        page_number=2,
        text="Les tarifs suivants sont applicables.",
        tables=[table],
    )

    elements = detect_page_structure(page)

    content_types = [element.content_type for element in elements]

    assert ContentType.TEXT in content_types
    assert ContentType.TABLE in content_types


def test_empty_page_returns_no_elements() -> None:
    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[],
    )

    assert detect_page_structure(page) == []

def test_detect_footnote_reference_for_table_row() -> None:
    table = ExtractedTable(
        page_number=1,
        bbox=(10.0, 100.0, 300.0, 200.0),
        headers=["Carte", "Tarif"],
        rows=[["Aurore Infinite*", "300 EUR"]],
    )
    page = ExtractedPage(
        page_number=1,
        text="* Patrimoine confie d'au moins 75 000 EUR.",
        tables=[table],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 210.0, 300.0, 230.0),
                text="* Patrimoine confie d'au moins 75 000 EUR.",
            )
        ],
    )

    elements = detect_page_structure(page)

    table_element = next(
        element
        for element in elements
        if element.content_type == ContentType.TABLE
    )

    assert table_element.metadata["footnotes"] == [
        {
            "marker": "*",
            "text": "Patrimoine confie d'au moins 75 000 EUR.",
        }
    ]


def test_table_without_footnote_reference_has_no_footnotes() -> None:
    table = ExtractedTable(
        page_number=1,
        bbox=(10.0, 100.0, 300.0, 200.0),
        headers=["Compte", "Tarif"],
        rows=[["Compte Essentiel", "1,50 EUR"]],
    )
    page = ExtractedPage(
        page_number=1,
        text="Une information generale sans reference.",
        tables=[table],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 210.0, 300.0, 230.0),
                text="Une information generale sans reference.",
            )
        ],
    )

    elements = detect_page_structure(page)

    table_element = next(
        element
        for element in elements
        if element.content_type == ContentType.TABLE
    )

    assert table_element.metadata["footnotes"] == []

def test_section_heading_is_preserved_in_metadata() -> None:
    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 10.0, 300.0, 30.0),
                text="2. Conditions generales",
            ),
        ],
    )

    elements = detect_page_structure(page)

    assert len(elements) == 1
    assert elements[0].metadata["section_title"] == (
        "2. Conditions generales"
    )


def test_paragraph_inherits_current_section_title() -> None:
    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 10.0, 300.0, 30.0),
                text="2. Conditions generales",
            ),
            ExtractedTextBlock(
                bbox=(10.0, 40.0, 300.0, 70.0),
                text="L'emprunteur doit presenter des revenus reguliers.",
            ),
        ],
    )

    elements = detect_page_structure(page)

    assert elements[1].metadata["section_title"] == (
        "2. Conditions generales"
    )


def test_new_section_heading_replaces_previous_title() -> None:
    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 10.0, 300.0, 30.0),
                text="2. Conditions generales",
            ),
            ExtractedTextBlock(
                bbox=(10.0, 40.0, 300.0, 70.0),
                text="L'emprunteur doit presenter des revenus reguliers.",
            ),
            ExtractedTextBlock(
                bbox=(10.0, 80.0, 300.0, 100.0),
                text="4. Garanties",
            ),
            ExtractedTextBlock(
                bbox=(10.0, 110.0, 300.0, 140.0),
                text="La banque peut demander une garantie.",
            ),
        ],
    )

    elements = detect_page_structure(page)

    assert elements[1].metadata["section_title"] == (
        "2. Conditions generales"
    )
    assert elements[3].metadata["section_title"] == "4. Garanties"


def test_table_inherits_current_section_title() -> None:
    table = ExtractedTable(
        page_number=1,
        bbox=(10.0, 50.0, 300.0, 150.0),
        headers=["Garantie", "Description"],
        rows=[["Hypotheque", "Surete immobiliere"]],
    )

    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[table],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 10.0, 300.0, 30.0),
                text="4. Garanties",
            ),
        ],
    )

    elements = detect_page_structure(page)

    table_element = next(
        element
        for element in elements
        if element.content_type == ContentType.TABLE
    )

    assert table_element.metadata["section_title"] == "4. Garanties"

def test_table_content_preserves_header_value_associations() -> None:
    table = ExtractedTable(
        page_number=1,
        bbox=(10.0, 20.0, 300.0, 200.0),
        headers=[
            "Compte",
            "Tenue de compte (par mois)",
            "Carte incluse",
        ],
        rows=[
            [
                "Compte Essentiel",
                "2,00 EUR",
                "Non",
            ],
        ],
    )

    page = ExtractedPage(
        page_number=1,
        text="",
        tables=[table],
    )

    elements = detect_page_structure(page)
    content = elements[0].content

    assert "Tenue de compte (par mois) : 2,00 EUR" in content
    assert "Compte : Compte Essentiel" in content
    assert "Carte incluse : Non" in content

def test_table_tracks_section_changes_inside_rows() -> None:
    table = ExtractedTable(
        page_number=2,
        bbox=(10.0, 50.0, 300.0, 250.0),
        headers=["Service", "", "Tarif"],
        rows=[
            ["Commission d'intervention", "", "8,00 EUR"],
            ["Rejet de chèque", "", "30,00 EUR"],
            ["6. Services divers", "", ""],
            ["Relevé de compte numérique", "", "Gratuit"],
            ["Clôture de compte", "", "Gratuit"],
        ],
    )

    page = ExtractedPage(
        page_number=2,
        text="",
        tables=[table],
        text_blocks=[
            ExtractedTextBlock(
                bbox=(10.0, 10.0, 300.0, 30.0),
                text="5. Incidents de paiement",
            ),
        ],
    )

    elements = detect_page_structure(page)

    table_element = next(
        element
        for element in elements
        if element.content_type == ContentType.TABLE
    )

    assert table_element.metadata["row_section_titles"] == [
        "5. Incidents de paiement",
        "5. Incidents de paiement",
        "6. Services divers",
        "6. Services divers",
        "6. Services divers",
    ]