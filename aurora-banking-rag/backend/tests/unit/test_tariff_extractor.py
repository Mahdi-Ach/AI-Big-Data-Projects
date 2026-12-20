from decimal import Decimal

from app.ingestion.chunker import IngestionChunk
from app.ingestion.tariff_extractor import TariffExtractor
from app.models.enums import ContentType, PricingType


def make_chunk(
    headers: list[str],
    rows: list[list[str]],
    section_title: str,
    footnotes: list[dict[str, str]] | None = None,
) -> IngestionChunk:
    content = "\n".join(
        [" | ".join(headers)]
        + [" | ".join(row) for row in rows]
    )
    return IngestionChunk(
        page_number=1,
        chunk_index=0,
        content_type=ContentType.TABLE,
        content=content,
        token_count=50,
        metadata={
            "headers": headers,
            "rows": rows,
            "section_title": section_title,
            "footnotes": footnotes or [],
        },
    )


def test_extract_fixed_tariff() -> None:
    chunk = make_chunk(
        ["Compte", "Tenue de compte (par mois)"],
        [["Compte Essentiel", "1,50 EUR"]],
        "1. Comptes",
    )
    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].service_name == "Tenue de compte"
    assert tariffs[0].value_text == "1,50 EUR"
    assert tariffs[0].pricing_type == PricingType.FIXED
    assert tariffs[0].amount == Decimal("1.50")
    assert tariffs[0].currency == "EUR"
    assert tariffs[0].conditions["offer"] == "Compte Essentiel"


def test_extract_free_tariff() -> None:
    chunk = make_chunk(
        ["Operation", "Tarif"],
        [["Retrait aux distributeurs Aurore", "Gratuit"]],
        "3. Retraits et paiements",
    )
    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].pricing_type == PricingType.FREE
    assert tariffs[0].amount is None


def test_extract_percentage_tariff() -> None:
    chunk = make_chunk(
        ["Operation", "Tarif"],
        [["Paiement par carte hors zone euro", "2,00 % du montant"]],
        "3. Retraits et paiements",
    )
    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].pricing_type == PricingType.PERCENTAGE
    assert tariffs[0].amount == Decimal("2.00")


def test_extract_multiple_offers_from_columns() -> None:
    chunk = make_chunk(
        ["Operation", "Essentiel", "Confort", "Premium"],
        [[
            "Retrait dans une autre banque",
            "1,00 EUR",
            "1,00 EUR",
            "Gratuit",
        ]],
        "3. Retraits et paiements",
    )
    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 3
    assert [tariff.conditions["offer"] for tariff in tariffs] == [
        "Essentiel",
        "Confort",
        "Premium",
    ]
    assert tariffs[0].amount == Decimal("1.00")
    assert tariffs[2].pricing_type == PricingType.FREE


def test_extract_footnote_condition() -> None:
    chunk = make_chunk(
        ["Carte", "Cotisation annuelle"],
        [["Aurore Infinite*", "300 EUR"]],
        "2. Cartes bancaires",
        [{
            "marker": "*",
            "text": "Patrimoine confié d'au moins 75 000 EUR.",
        }],
    )
    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].conditions["footnotes"] == [
        "Patrimoine confié d'au moins 75 000 EUR."
    ]

def test_extract_account_table_with_additional_conditions() -> None:
    chunk = make_chunk(
        [
            "Compte",
            "Tenue de compte (par mois)",
            "Carte incluse",
            "Conditions",
        ],
        [[
            "Compte Premium",
            "17,50 EUR",
            "Aurore Plus",
            "Revenus domiciliés d'au moins 3 000 EUR par mois",
        ]],
        "1. Comptes",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].service_name == "Tenue de compte"
    assert tariffs[0].amount == Decimal("17.50")
    assert tariffs[0].conditions["offer"] == "Compte Premium"
    assert tariffs[0].conditions["card_included"] == "Aurore Plus"
    assert "3 000 EUR" in tariffs[0].conditions["requirements"]


def test_extract_card_table_without_treating_metadata_as_tariffs() -> None:
    chunk = make_chunk(
        [
            "Carte",
            "Cotisation annuelle",
            "Type de debit",
            "Remarque",
        ],
        [[
            "Aurore Infinite*",
            "300 EUR",
            "Immediat ou differe",
            "Reservee aux clients Premium*",
        ]],
        "2. Cartes bancaires",
        [{
            "marker": "*",
            "text": "Patrimoine confie d'au moins 75 000 EUR.",
        }],
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].service_name == "Aurore Infinite"
    assert tariffs[0].amount == Decimal("300")
    assert tariffs[0].conditions["debit_type"] == "Immediat ou differe"
    assert tariffs[0].conditions["remark"] == "Reservee aux clients Premium*"
    assert tariffs[0].conditions["footnotes"] == [
        "Patrimoine confie d'au moins 75 000 EUR."
    ]

def test_monthly_fixed_tariff_is_not_conditional() -> None:
    extractor = TariffExtractor()

    pricing_type, amount, currency = extractor._parse_value(
        "17,50 EUR par mois"
    )

    assert pricing_type == PricingType.FIXED
    assert amount == Decimal("17.50")
    assert currency == "EUR"


def test_conditional_tariff_extracts_amount_after_puis() -> None:
    extractor = TariffExtractor()

    pricing_type, amount, currency = extractor._parse_value(
        "3 gratuits par mois, puis 1,00 EUR"
    )

    assert pricing_type == PricingType.CONDITIONAL
    assert amount == Decimal("1.00")
    assert currency == "EUR"

def test_extract_compound_tariff() -> None:
    chunk = make_chunk(
        headers=["Operation", "Tarif"],
        rows=[["Paiement par carte", "3,00 EUR + 2,00 % du montant"]],
        section_title="3. Retraits et paiements",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    tariff = tariffs[0]

    assert tariff.pricing_type == PricingType.OTHER
    assert tariff.amount is None
    assert tariff.currency is None
    assert tariff.components == [
        {
            "pricing_type": "fixed",
            "amount": "3.00",
            "currency": "EUR",
        },
        {
            "pricing_type": "percentage",
            "amount": "2.00",
            "currency": None,
        },
    ]


def test_extract_tariff_with_cap() -> None:
    chunk = make_chunk(
        headers=["Operation", "Tarif"],
        rows=[
            [
                "Retrait",
                "8,00 EUR par operation, plafonnee a 80,00 EUR par mois",
            ],
        ],
        section_title="3. Retraits et paiements",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].amount == Decimal("8.00")
    assert tariffs[0].currency == "EUR"
    assert tariffs[0].conditions["cap"] == {
        "amount": "80.00",
        "currency": "EUR",
        "period": "mois",
    }

def test_extract_rejected_cheque_below_50_eur_threshold() -> None:
    chunk = make_chunk(
        headers=["Operation", "Tarif"],
        rows=[[
            "Rejet de cheque pour provision insuffisante (cheque de moins de 50 EUR)",
            "30,00 EUR",
        ]],
        section_title="5. Incidents de paiement",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].service_name == "Rejet de cheque pour provision insuffisante"
    assert tariffs[0].amount == Decimal("30.00")
    assert tariffs[0].conditions["cheque_amount"] == {
        "operator": "less_than",
        "amount": "50",
        "currency": "EUR",
    }


def test_extract_rejected_cheque_from_50_eur_threshold() -> None:
    chunk = make_chunk(
        headers=["Operation", "Tarif"],
        rows=[[
            "Rejet de cheque pour provision insuffisante (cheque de 50 EUR ou plus)",
            "50,00 EUR",
        ]],
        section_title="5. Incidents de paiement",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].service_name == "Rejet de cheque pour provision insuffisante"
    assert tariffs[0].amount == Decimal("50.00")
    assert tariffs[0].conditions["cheque_amount"] == {
        "operator": "greater_than_or_equal",
        "amount": "50",
        "currency": "EUR",
    }

def test_extract_compound_tariff_with_text_component() -> None:
    chunk = make_chunk(
        headers=["Operation", "Tarif"],
        rows=[[
            "Virement international",
            "18,00 EUR + frais de la banque correspondante",
        ]],
        section_title="4. Virements",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].components == [
        {
            "pricing_type": "fixed",
            "amount": "18.00",
            "currency": "EUR",
        },
        {
            "pricing_type": "other",
            "value_text": "frais de la banque correspondante",
        },
    ]

def test_extract_rejected_cheque_pdf_wording_below_50_eur() -> None:
    chunk = make_chunk(
        headers=["Opération", "", "Tarif"],
        rows=[[
            "Rejet de chèque pour provision insuffisante "
            "(montant inférieur à 50 EUR)",
            "",
            "30,00 EUR",
        ]],
        section_title="5. Incidents de paiement",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].amount == Decimal("30.00")
    assert tariffs[0].conditions["cheque_amount"] == {
        "operator": "less_than",
        "amount": "50",
        "currency": "EUR",
    }


def test_extract_rejected_cheque_pdf_wording_from_50_eur() -> None:
    chunk = make_chunk(
        headers=["Opération", "", "Tarif"],
        rows=[[
            "Rejet de chèque pour provision insuffisante "
            "(montant de 50 EUR ou plus)",
            "",
            "50,00 EUR",
        ]],
        section_title="5. Incidents de paiement",
    )

    tariffs = TariffExtractor().extract(chunk)

    assert len(tariffs) == 1
    assert tariffs[0].amount == Decimal("50.00")
    assert tariffs[0].conditions["cheque_amount"] == {
        "operator": "greater_than_or_equal",
        "amount": "50",
        "currency": "EUR",
    }
