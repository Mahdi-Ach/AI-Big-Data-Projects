import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.embeddings.embedding_service import EmbeddingService, embedding_service
from app.ingestion.chunker import DocumentChunker, IngestionChunk
from app.ingestion.pdf_extractor import extract_pdf
from app.ingestion.structure_detector import detect_page_structure
from app.ingestion.tariff_extractor import TariffExtractor
from app.models.bank import Bank
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import ContentType, DocumentStatus
from app.models.tariff_information import TariffInformation


@dataclass(frozen=True)
class IngestionResult:
    """Summary of a successfully ingested PDF."""

    document_id: UUID
    document_version_id: UUID
    version_number: int
    file_hash: str
    pages_count: int
    chunks_count: int
    embeddings_count: int


class IngestionService:
    """Orchestrate PDF extraction, chunking, embeddings and persistence."""

    def __init__(
        self,
        embedding_service_instance: EmbeddingService | None = None,
        chunker: DocumentChunker | None = None,
    ) -> None:
        self.embedding_service = (
            embedding_service_instance or embedding_service
        )
        self.chunker = chunker
        self.tariff_extractor = TariffExtractor()



    @staticmethod
    def _build_embedding_text(chunk: IngestionChunk) -> str:
        """Build a contextual representation for semantic embeddings."""
        parts: list[str] = []

        section_title = chunk.metadata.get("section_title")

        if isinstance(section_title, str) and section_title:
            parts.append(f"Rubrique : {section_title}")

        if chunk.content_type == ContentType.TABLE:
            parts.append("Type de contenu : tableau")

            headers = chunk.metadata.get("headers")
            if isinstance(headers, list):
                valid_headers = [
                    value for value in headers
                    if isinstance(value, str)
                ]
                if valid_headers:
                    parts.append(
                        "Colonnes : " + " | ".join(valid_headers)
                    )

        elif chunk.content_type == ContentType.QA:
            parts.append("Type de contenu : question-réponse")

        else:
            parts.append("Type de contenu : texte")

        parts.append(chunk.content)

        return "\n".join(parts)

    
    @staticmethod
    def _calculate_file_hash(file_path: Path) -> str:
        """Calculate the SHA-256 hash of a PDF."""
        sha256 = hashlib.sha256()

        with file_path.open("rb") as file:
            for block in iter(lambda: file.read(1024 * 1024), b""):
                sha256.update(block)

        return sha256.hexdigest()

    @staticmethod
    def _find_or_create_document(
        db: Session,
        bank_id: UUID,
        title: str,
        category: str,
        description: str | None,
    ) -> Document:
        """Reuse a document with the same bank, title and category."""
        statement = select(Document).where(
            Document.bank_id == bank_id,
            Document.title == title,
            Document.category == category,
        )
        document = db.scalar(statement)

        if document is not None:
            return document

        document = Document(
            bank_id=bank_id,
            title=title,
            category=category,
            description=description,
        )
        db.add(document)
        db.flush()

        return document

    @staticmethod
    def _get_next_version_number(
        db: Session,
        document_id: UUID,
    ) -> int:
        """Return the next sequential version number."""
        statement = select(
            func.coalesce(func.max(DocumentVersion.version_number), 0)
        ).where(DocumentVersion.document_id == document_id)

        return int(db.scalar(statement) or 0) + 1

    def _create_chunks_and_embeddings(
        self,
        db: Session,
        document_version_id: UUID,
        chunks: list[IngestionChunk],
        embeddings: list[list[float]],
        tariff_effective_from: date | None = None,
        tariff_effective_until: date | None = None,
    ) -> None:
        """Persist chunks and their corresponding embeddings."""
        if len(chunks) != len(embeddings):
            raise ValueError(
                "The number of embeddings does not match the number of chunks."
            )

        database_chunks = [
            Chunk(
                document_version_id=document_version_id,
                content=chunk.content,
                content_type=chunk.content_type,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                token_count=chunk.token_count,
                metadata_=chunk.metadata,
            )
            for chunk in chunks
        ]

        db.add_all(database_chunks)
        db.flush()

        database_embeddings = [
            ChunkEmbedding(
                chunk_id=chunk.id,
                model_name=self.embedding_service.model_name,
                embedding=embedding,
            )
            for chunk, embedding in zip(
                database_chunks,
                embeddings,
                strict=True,
            )
        ]

        db.add_all(database_embeddings)
        tariff_records: list[TariffInformation] = []

        for ingestion_chunk, database_chunk in zip(
            chunks,
            database_chunks,
            strict=True,
        ):
            extracted_tariffs = self.tariff_extractor.extract(
                ingestion_chunk,
                effective_from=tariff_effective_from,
                effective_until=tariff_effective_until,
            )

            for tariff in extracted_tariffs:
                tariff_records.append(
                    TariffInformation(
                        chunk_id=database_chunk.id,
                        service_key=tariff.service_key,
                        service_name=tariff.service_name,
                        value_text=tariff.value_text,
                        pricing_type=tariff.pricing_type,
                        amount=tariff.amount,
                        currency=tariff.currency,
                        components=tariff.components,
                        conditions=tariff.conditions,
                        effective_from=tariff.effective_from,
                        effective_until=tariff.effective_until,
                        validity_status=tariff.validity_status,
                    )
                )

        if tariff_records:
            db.add_all(tariff_records)

    def reindex_document_version(
        self,
        db: Session,
        document_version_id: UUID,
    ) -> IngestionResult:
        """Rebuild chunks, embeddings and tariffs for an existing version."""
        document_version = db.get(
            DocumentVersion,
            document_version_id,
        )

        if document_version is None:
            raise ValueError(
                f"Document version not found: {document_version_id}"
            )

        path = Path(document_version.file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"PDF file not found: {path}"
            )

        if path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported.")

        try:
            # 1. Extract and prepare the PDF without modifying existing data.
            pages = extract_pdf(path)

            if not pages:
                raise ValueError("The PDF contains no extractable pages.")

            document_text = "\n".join(
                block.text
                for page in pages
                for block in page.text_blocks
            )

            tariff_effective_from, tariff_effective_until = (
                self.tariff_extractor.extract_validity_period(
                    document_text
                )
            )

            structured_elements = []
            for page in pages:
                structured_elements.extend(
                    detect_page_structure(page)
                )

            chunker = self.chunker or DocumentChunker()
            chunks = chunker.chunk_elements(structured_elements)

            if not chunks:
                raise ValueError(
                    "No chunks could be generated from the PDF."
                )

            embeddings = self.embedding_service.encode_passages(
                [
                    self._build_embedding_text(chunk)
                    for chunk in chunks
                ]
            )

            if len(chunks) != len(embeddings):
                raise ValueError(
                    "The number of embeddings does not match "
                    "the number of chunks."
                )

            # 2. Delete old chunks only after preparation succeeds.
            old_chunks = db.scalars(
                select(Chunk).where(
                    Chunk.document_version_id == document_version.id
                )
            ).all()

            for old_chunk in old_chunks:
                db.delete(old_chunk)

            db.flush()

            # 3. Persist the rebuilt data.
            self._create_chunks_and_embeddings(
                db=db,
                document_version_id=document_version.id,
                chunks=chunks,
                embeddings=embeddings,
                tariff_effective_from=tariff_effective_from,
                tariff_effective_until=tariff_effective_until,
            )

            # 4. Commit without changing the document version identity.
            db.commit()

            return IngestionResult(
                document_id=document_version.document_id,
                document_version_id=document_version.id,
                version_number=document_version.version_number,
                file_hash=document_version.file_hash,
                pages_count=len(pages),
                chunks_count=len(chunks),
                embeddings_count=len(embeddings),
            )

        except Exception:
            db.rollback()
            raise

    def ingest_pdf(
        self,
        db: Session,
        bank_id: UUID,
        file_path: str | Path,
        title: str,
        category: str,
        effective_from: date,
        language: str = "fr",
        effective_until: date | None = None,
        description: str | None = None,
    ) -> IngestionResult:
        """Ingest a PDF and persist its chunks and embeddings."""
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(f"PDF file not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported.")

        if effective_until is not None and effective_until < effective_from:
            raise ValueError(
                "effective_until cannot be earlier than effective_from."
            )

        file_hash = self._calculate_file_hash(path)

        existing_version = db.scalar(
            select(DocumentVersion).where(
                DocumentVersion.file_hash == file_hash
            )
        )

        if existing_version is not None:
            raise ValueError(
                "This PDF has already been ingested "
                f"(version ID: {existing_version.id})."
            )

        bank = db.get(Bank, bank_id)
        if bank is None:
            raise ValueError(f"Bank not found: {bank_id}")

        document = self._find_or_create_document(
            db=db,
            bank_id=bank_id,
            title=title,
            category=category,
            description=description,
        )

        version_number = self._get_next_version_number(
            db=db,
            document_id=document.id,
        )

        document_version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            file_path=str(path.resolve()),
            file_hash=file_hash,
            language=language,
            effective_from=effective_from,
            effective_until=effective_until,
            status=DocumentStatus.PROCESSING,
        )

        db.add(document_version)
        db.commit()
        db.refresh(document_version)

        try:
            pages = extract_pdf(path)

            if not pages:
                raise ValueError("The PDF contains no extractable pages.")

            document_text = "\n".join(
                block.text
                for page in pages
                for block in page.text_blocks
            )

            tariff_effective_from, tariff_effective_until = (
                self.tariff_extractor.extract_validity_period(document_text)
            )

            structured_elements = []
            for page in pages:
                structured_elements.extend(detect_page_structure(page))

            if self.chunker is None:
                self.chunker = DocumentChunker()

            chunks = self.chunker.chunk_elements(structured_elements)

            if not chunks:
                raise ValueError("No chunks could be generated from the PDF.")

            embeddings = self.embedding_service.encode_passages(
                [self._build_embedding_text(chunk) for chunk in chunks]
            )

            self._create_chunks_and_embeddings(
                db=db,
                document_version_id=document_version.id,
                chunks=chunks,
                embeddings=embeddings,
                tariff_effective_from=tariff_effective_from,
                tariff_effective_until=tariff_effective_until,
            )

            document_version.status = DocumentStatus.READY
            db.commit()

            return IngestionResult(
                document_id=document.id,
                document_version_id=document_version.id,
                version_number=version_number,
                file_hash=file_hash,
                pages_count=len(pages),
                chunks_count=len(chunks),
                embeddings_count=len(embeddings),
            )

        except Exception:
            db.rollback()

            failed_version = db.get(
                DocumentVersion,
                document_version.id,
            )

            if failed_version is not None:
                failed_version.status = DocumentStatus.FAILED
                db.commit()

            raise


ingestion_service = IngestionService()
