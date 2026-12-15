
from uuid import UUID

from sqlalchemy import and_, select

from app.db.session import SessionLocal
from app.embeddings.embedding_service import embedding_service
from app.ingestion.chunker import IngestionChunk
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.services.ingestion_service import IngestionService

BANK_ID = UUID("69b9e3cd-7d48-4378-ac98-3d949c24fdd0")

# Sécurité : aucune modification en mode simulation.
DRY_RUN = False

def main() -> None:
    db = SessionLocal()

    try:
        stmt = (
            select(Chunk, ChunkEmbedding)
            .join(
                DocumentVersion,
                Chunk.document_version_id == DocumentVersion.id,
            )
            .join(
                Document,
                DocumentVersion.document_id == Document.id,
            )
            .outerjoin(
                ChunkEmbedding,
                and_(
                    ChunkEmbedding.chunk_id == Chunk.id,
                    ChunkEmbedding.model_name == embedding_service.model_name,
                ),
            )
            .where(Document.bank_id == BANK_ID)
            .order_by(Chunk.page_number, Chunk.chunk_index)
        )

        rows = db.execute(stmt).all()

        if not rows:
            raise RuntimeError("Aucun chunk trouvé pour cette banque.")

        missing = [
            chunk.id for chunk, embedding in rows
            if embedding is None
        ]

        if missing:
            raise RuntimeError(
                f"{len(missing)} chunks n'ont pas d'embedding "
                f"pour le modèle {embedding_service.model_name}."
            )

        ingestion_service = IngestionService()

        chunks = [
            IngestionChunk(
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                content_type=chunk.content_type,
                content=chunk.content,
                token_count=chunk.token_count,
                metadata=chunk.metadata_ or {},
            )
            for chunk, _ in rows
        ]

        texts = [
            ingestion_service._build_embedding_text(chunk)
            for chunk in chunks
        ]

        vectors = embedding_service.encode_passages(texts)

        if len(vectors) != len(rows):
            raise RuntimeError("Nombre de vecteurs incorrect.")

        expected_dimension = 384

        if any(len(vector) != expected_dimension for vector in vectors):
            raise RuntimeError("Dimension incorrecte des embeddings.")

        print(f"Banque : {BANK_ID}")
        print(f"Modèle : {embedding_service.model_name}")
        print(f"Chunks trouvés : {len(rows)}")
        print(f"Embeddings recalculés : {len(vectors)}")
        print(f"Dimension des vecteurs : {expected_dimension}")

        if DRY_RUN:
            print("MODE SIMULATION : aucune modification en base.")
        else:
            for (_, embedding), vector in zip(rows, vectors, strict=True):
                embedding.embedding = vector

            db.commit()
            print("Réindexation terminée avec succès.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
