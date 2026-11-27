
from pathlib import Path

from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages
from app.ingestion.document_metadata import DOCUMENT_METADATA
from app.processing.chunker import create_chunks
from app.processing.chunk_validator import validate_and_identify_chunks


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
    prepared_chunks = validate_and_identify_chunks(chunks)

    print("===== CHUNK VALIDATION =====")
    print(f"Total chunks : {len(prepared_chunks)}")
    print(
        f"Unique IDs : "
        f"{len(set(c['chunk_id'] for c in prepared_chunks))}"
    )

    for chunk in prepared_chunks[:3]:
        print("\nChunk ID :", chunk["chunk_id"])
        print("Document ID :", chunk["metadata"]["document_id"])
        print("Type :", chunk["metadata"]["chunk_type"])
        print("Content :", chunk["content"][:150])


if __name__ == "__main__":
    main()
