
DOCUMENT_METADATA = {
    "tarifs_particuliers_2025.pdf": {
        "institution": "Banque Aurore",
        "document_type": "tariff_brochure",
        "document_version": "2025.2",
        "document_status": "expired",
        "is_fictional": True,
        "source_type": "synthetic_demo",
        "valid_from": "2025-01-01",
        "valid_until": "2025-12-31",
        "replaced_by": "brochure tarifaire 2026",
        "currency": "EUR"
    },
    "credit_immobilier.pdf": {
        "institution": "Banque Aurore",
        "document_type": "mortgage_guide",
        "document_version": "unknown",
        "document_status": "unknown",
        "is_fictional": True,
        "source_type": "synthetic_demo",
        "valid_from": None,
        "valid_until": None,
        "replaced_by": None,
        "currency": "EUR"
    }
}


def get_document_metadata(
    document_name: str,
    custom_metadata: dict | None = None
) -> dict:

    if custom_metadata is not None:
        return custom_metadata.copy()

    metadata = DOCUMENT_METADATA.get(document_name)

    if metadata is None:
        raise ValueError(
            f"Metadonnees introuvables pour le document : {document_name}"
        )

    return metadata.copy()
