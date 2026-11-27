
import hashlib
from datetime import date
from pathlib import Path

from app.ingestion.loader import load_document
from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages
from app.ingestion.normalizer import normalize_pages
from app.ingestion.metadata import get_document_metadata
from app.processing.chunker import create_chunks
from app.processing.chunk_validator import validate_and_identify_chunks

from app.embeddings.encoder import EmbeddingEncoder

from app.database.models import Document, Chunk
from app.database.repositories import save_document, save_chunks


def ingest_pdf(
    file_path: str,
    document_metadata: dict | None = None
) -> dict:

    # 1. Charger et valider le PDF
    path = load_document(file_path)

    # Métadonnées propres au document
    metadata = get_document_metadata(
        document_name=path.name,
        custom_metadata=document_metadata
    )
    required_fields = [
        "institution",
        "document_type",
        "document_version",
        "document_status",
        "is_fictional",
        "source_type",
    ]

    missing_fields = [
        field for field in required_fields
        if field not in metadata
    ]

    if missing_fields:
        raise ValueError(
            f"Métadonnées manquantes : {', '.join(missing_fields)}"
        )
    # Identifiant déterministe basé sur le contenu du PDF
    file_hash = hashlib.sha256()

    with path.open("rb") as pdf_file:
        for block in iter(lambda: pdf_file.read(1024 * 1024), b""):
            file_hash.update(block)

    metadata["document_id"] = file_hash.hexdigest()

    # 2. Extraction
    extracted_pages = extract_pdf(str(path))

    # 3. Nettoyage
    cleaned_pages = clean_pages(extracted_pages)

    # 4. Normalisation
    normalized_items = normalize_pages(
        cleaned_pages,
        document_name=path.name,
        document_metadata=metadata
    )

    # 5. Chunking
    raw_chunks = create_chunks(normalized_items)

    # 6. Validation et génération des identifiants
    prepared_chunks = validate_and_identify_chunks(raw_chunks)

    if not prepared_chunks:
        raise ValueError("Aucun chunk exploitable dans ce document.")

    document_id = prepared_chunks[0]["metadata"]["document_id"]

    # 7. Génération des embeddings
    encoder = EmbeddingEncoder()

    texts = [
        chunk["content"]
        for chunk in prepared_chunks
    ]

    embeddings = encoder.encode_documents(texts)

    if len(embeddings) != len(prepared_chunks):
        raise ValueError("Le nombre d'embeddings ne correspond pas aux chunks.")

    # 8. Construction de l'objet Document
    document = Document(
        document_id=document_id,
        filename=path.name,
        institution=metadata["institution"],
        is_fictional=metadata["is_fictional"],
        source_type=metadata["source_type"],
        document_version=metadata["document_version"],
        document_status=metadata["document_status"],
        valid_from=(
            date.fromisoformat(metadata["valid_from"])
            if metadata.get("valid_from")
            else None
        ),
        valid_until=(
            date.fromisoformat(metadata["valid_until"])
            if metadata.get("valid_until")
            else None
        ),
        replaced_by=metadata.get("replaced_by"),
        access_level=metadata.get("access_level", "PUBLIC"),
        allowed_roles=metadata.get("allowed_roles", []),
        allowed_users=metadata.get("allowed_users", []),
        metadata=metadata
    )

    # 9. Construction des objets Chunk
    chunks = []

    for prepared, embedding in zip(prepared_chunks, embeddings):

        chunk_metadata = prepared["metadata"]

        chunks.append(
            Chunk(
                chunk_id=prepared["chunk_id"],
                document_id=document_id,
                content=prepared["content"],
                chunk_type=chunk_metadata["chunk_type"],
                page=chunk_metadata["page"],
                section=chunk_metadata.get("section"),
                chunk_index=chunk_metadata.get("chunk_index"),
                table_number=chunk_metadata.get("table_number"),
                row_index=chunk_metadata.get("row_index"),
                embedding=embedding.tolist(),
                metadata=chunk_metadata
            )
        )

    # 10. Enregistrement dans PostgreSQL
    save_document(document)
    save_chunks(chunks)

    return {
        "document_id": document_id,
        "filename": path.name,
        "pages": len(extracted_pages),
        "normalized_items": len(normalized_items),
        "chunks": len(chunks),
        "embeddings_dimensions": len(chunks[0].embedding),
        "status": "indexed"
    }
