
from pathlib import Path

from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages
from app.processing.chunker import create_chunks
from app.ingestion.document_metadata import DOCUMENT_METADATA

PDF_PATH = Path("data/raw/tarifs_particuliers_2025.pdf")


def main():
    pages = extract_pdf(str(PDF_PATH))
    cleaned_pages = clean_pages(pages)

    items = normalize_pages(
        cleaned_pages,
        document_name=PDF_PATH.name,
        document_metadata=DOCUMENT_METADATA
    )

    chunks = create_chunks(items)

    print("===== CHUNKING RESULTS =====")
    print(f"Total chunks: {len(chunks)}")

    for index, chunk in enumerate(chunks, start=1):
        print(f"\n--- CHUNK {index} ---")
        print(f"Type: {chunk['metadata']['chunk_type']}")
        print(f"Metadata: {chunk['metadata']}")
        print(f"Content:\n{chunk['content']}")


if __name__ == "__main__":
    main()
