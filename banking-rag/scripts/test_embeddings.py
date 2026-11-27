
from pathlib import Path

from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages
from app.ingestion.document_metadata import DOCUMENT_METADATA
from app.processing.chunker import create_chunks
from app.processing.chunk_validator import validate_and_identify_chunks
from app.embeddings.encoder import EmbeddingEncoder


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

    encoder = EmbeddingEncoder()

    # Tester uniquement les 3 premiers chunks
    texts = [
        chunk["content"]
        for chunk in prepared_chunks[:3]
    ]

    embeddings = encoder.encode_documents(texts)

    question = "Combien coûte le Compte Essentiel par mois ?"
    query_embedding = encoder.encode_query(question)

    print("===== EMBEDDING TEST =====")
    print("Nombre de chunks :", len(texts))
    print("Shape des embeddings :", embeddings.shape)
    print("Dimension du vecteur :", len(embeddings[0]))
    print("Dimension de la question :", len(query_embedding))
    print("Premiers nombres :", embeddings[0][:5])


if __name__ == "__main__":
    main()
