from pathlib import Path

from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages


PDF_PATH = Path("data/raw/tarifs_particuliers_2025.pdf")


def main():
    # Extraction
    pages = extract_pdf(str(PDF_PATH))

    # Nettoyage
    cleaned_pages = clean_pages(pages)

    # Normalisation
    items = normalize_pages(
        cleaned_pages,
        document_name=PDF_PATH.name
    )

    print("===== NORMALIZATION RESULTS =====")
    print(f"Total items: {len(items)}")

    for index, item in enumerate(items, start=1):
        print(f"\n--- ITEM {index} ---")
        print(f"Document: {item['document_name']}")
        print(f"Page: {item['page_number']}")
        print(f"Type: {item['content_type']}")
        print(f"Metadata: {item['metadata']}")
        print(f"Content: {item['content']}")


if __name__ == "__main__":
    main()