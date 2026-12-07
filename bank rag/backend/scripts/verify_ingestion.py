import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pymupdf
from sqlalchemy import func, select
from transformers import AutoTokenizer

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import (
    MODEL_NAME,
    EmbeddingGenerator,
)
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.services.ingestion_service import IngestionService


def main() -> None:
    unique_id = uuid4().hex[:8]
    title = f"Integration test {unique_id}"
    document_id = None

    with tempfile.TemporaryDirectory() as temp_dir:
        pdf_path = Path(temp_dir) / "integration_test.pdf"

        pdf = pymupdf.open()
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            "Compte Essentiel. Cotisation mensuelle : 1,50 EUR. "
            "Les virements SEPA sont inclus dans cette offre.",
            fontsize=12,
        )
        pdf.save(pdf_path)
        pdf.close()

        print("Chargement du tokenizer...")
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

        print("Chargement du modèle d'embeddings...")
        embedding_generator = EmbeddingGenerator(device="cpu")

        with SessionLocal() as db:
            try:
                service = IngestionService(
                    db=db,
                    tokenizer=tokenizer,
                    embedding_generator=embedding_generator,
                )

                print("Ingestion du PDF dans PostgreSQL...")
                result = service.ingest_pdf(
                    pdf_path,
                    bank_name="Integration Test Bank",
                    title=title,
                    category="tariffs",
                    language="fr",
                    effective_from=datetime(
                        2026, 1, 1, tzinfo=timezone.utc
                    ),
                )
                document_id = result.document_id

                chunk_count = db.scalar(
                    select(func.count())
                    .select_from(Chunk)
                    .join(
                        DocumentVersion,
                        Chunk.document_version_id == DocumentVersion.id,
                    )
                    .where(DocumentVersion.document_id == document_id)
                )

                embedding_count = db.scalar(
                    select(func.count())
                    .select_from(ChunkEmbedding)
                    .join(Chunk, ChunkEmbedding.chunk_id == Chunk.id)
                    .join(
                        DocumentVersion,
                        Chunk.document_version_id == DocumentVersion.id,
                    )
                    .where(DocumentVersion.document_id == document_id)
                )

                version_count = db.scalar(
                    select(func.count())
                    .select_from(DocumentVersion)
                    .where(DocumentVersion.document_id == document_id)
                )

                first_embedding = db.scalar(
                    select(ChunkEmbedding)
                    .join(Chunk, ChunkEmbedding.chunk_id == Chunk.id)
                    .join(
                        DocumentVersion,
                        Chunk.document_version_id == DocumentVersion.id,
                    )
                    .where(DocumentVersion.document_id == document_id)
                )

                assert chunk_count == result.chunk_count
                assert embedding_count == result.embedding_count
                assert version_count == 1
                assert first_embedding is not None
                assert len(first_embedding.embedding) == 384

                print("\nINGESTION VALIDEE")
                print(f"Document ID : {result.document_id}")
                print(f"Version ID  : {result.version_id}")
                print(f"Chunks      : {chunk_count}")
                print(f"Embeddings  : {embedding_count}")
                print(f"Dimension   : {len(first_embedding.embedding)}")
                print(f"SHA-256     : {result.file_hash}")

            finally:
                if document_id is not None:
                    document = db.get(Document, document_id)
                    if document is not None:
                        db.delete(document)
                        db.commit()
                        print("\nDonnées de démonstration supprimées.")


if __name__ == "__main__":
    main()
