
from pathlib import Path

from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages
from app.ingestion.document_metadata import DOCUMENT_METADATA
from app.processing.chunker import create_chunks
from app.processing.chunk_validator import validate_and_identify_chunks
from app.retrieval.keyword_search import KeywordSearch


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

    keyword_search = KeywordSearch(prepared_chunks)

    question = "Combien coûte le Compte Essentiel par mois ?"

    results = keyword_search.search(question, top_k=5)

    print("===== KEYWORD SEARCH (BM25) =====")
    print("Question :", question)

    for rank, result in enumerate(results, start=1):
        chunk = result["chunk"]
        metadata = chunk["metadata"]

        print(f"\n--- Résultat {rank} ---")
        print("Score BM25 :", round(result["score"], 4))
        print("Type :", metadata["chunk_type"])
        print("Page :", metadata["page"])
        print("Section :", metadata.get("section"))
        print("Contenu :")
        print(chunk["content"][:500])


if __name__ == "__main__":
    main()
