import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import (
    MODEL_NAME,
    EmbeddingGenerator,
)
from app.ingestion.chunker import (
    TokenizerProtocol,
    chunk_extracted_pdf,
)
from app.ingestion.pdf_extractor import extract_pdf
from app.ingestion.text_normalizer import normalize_extracted_pdf
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import (
    DocumentVersion,
    IngestionStatus,
)


@dataclass(frozen=True)
class IngestionResult:
    document_id: UUID
    version_id: UUID
    chunk_count: int
    embedding_count: int
    file_hash: str


class IngestionService:
    """Orchestre l'ingestion d'un document PDF bancaire."""

    def __init__(
        self,
        db: Session,
        tokenizer: TokenizerProtocol,
        embedding_generator: EmbeddingGenerator,
    ) -> None:
        self.db = db
        self.tokenizer = tokenizer
        self.embedding_generator = embedding_generator

    def ingest_pdf(
        self,
        file_path: Path,
        *,
        bank_name: str,
        title: str,
        category: str,
        language: str,
        effective_from: datetime,
        version_number: int = 1,
        published_at: datetime | None = None,
        effective_until: datetime | None = None,
        source_url: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> IngestionResult:
        """Extrait, transforme et enregistre un document PDF."""

        if version_number <= 0:
            raise ValueError("version_number must be greater than zero.")

        if effective_from.tzinfo is None:
            raise ValueError("effective_from must be timezone-aware.")

        if effective_until is not None:
            if effective_until.tzinfo is None:
                raise ValueError("effective_until must be timezone-aware.")
            if effective_until <= effective_from:
                raise ValueError("effective_until must be after effective_from.")

        resolved_path = file_path.resolve()

        if len(str(resolved_path)) > 500:
            raise ValueError("PDF file path cannot exceed 500 characters.")

        file_hash = self._calculate_file_hash(resolved_path)

        pdf = extract_pdf(resolved_path)
        if not pdf.has_text:
            raise ValueError("The PDF contains no extractable text.")

        normalized_pdf = normalize_extracted_pdf(pdf)

        chunks = chunk_extracted_pdf(
            normalized_pdf,
            self.tokenizer,
        )

        if not chunks:
            raise ValueError("No text chunks were generated.")

        vectors = self.embedding_generator.encode_passages([chunk.content for chunk in chunks])

        if len(vectors) != len(chunks):
            raise ValueError("Embedding count does not match chunk count.")

        document = Document(
            bank_name=bank_name,
            title=title,
            category=category,
            language=language,
            source_url=source_url,
            metadata_={
                **(metadata or {}),
                "pdf_metadata": pdf.metadata,
                "page_count": pdf.page_count,
            },
        )

        try:
            self.db.add(document)
            self.db.flush()

            version = DocumentVersion(
                document_id=document.id,
                version_number=version_number,
                published_at=published_at,
                effective_from=effective_from,
                effective_until=effective_until,
                file_path=str(resolved_path),
                file_hash=file_hash,
                ingestion_status=IngestionStatus.PROCESSING,
            )

            self.db.add(version)
            self.db.flush()

            for chunk_data in chunks:
                chunk = Chunk(
                    document_version_id=version.id,
                    chunk_index=chunk_data.chunk_index,
                    content=chunk_data.content,
                    page_number=chunk_data.page_number,
                    metadata_={
                        "token_count": chunk_data.token_count,
                    },
                )
                self.db.add(chunk)
                self.db.flush()

                embedding = ChunkEmbedding(
                    chunk_id=chunk.id,
                    embedding_model=MODEL_NAME,
                    embedding=vectors[chunk_data.chunk_index],
                )
                self.db.add(embedding)

            version.ingestion_status = IngestionStatus.COMPLETED
            self.db.commit()

            return IngestionResult(
                document_id=document.id,
                version_id=version.id,
                chunk_count=len(chunks),
                embedding_count=len(vectors),
                file_hash=file_hash,
            )

        except Exception:
            self.db.rollback()
            raise

    @staticmethod
    def _calculate_file_hash(file_path: Path) -> str:
        """Calcule le SHA-256 du fichier par blocs."""

        digest = hashlib.sha256()

        with file_path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(block)

        return digest.hexdigest()
