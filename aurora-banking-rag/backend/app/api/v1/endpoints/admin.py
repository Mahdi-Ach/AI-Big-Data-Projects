
import uuid
from datetime import date
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import get_current_admin
from app.db.session import get_db
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import DocumentStatus
from app.models.user import User
from app.schemas.document import DocumentIngestionResponse, DocumentResponse
from app.services.ingestion_service import ingestion_service

router = APIRouter()


@router.get("/stats", response_model=dict[str, int])
def get_admin_stats(
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, int]:
    """Return document and indexing statistics for the admin's bank."""

    documents_count = db.scalar(
        select(func.count())
        .select_from(Document)
        .where(Document.bank_id == current_admin.bank_id)
    ) or 0

    versions_count = db.scalar(
        select(func.count())
        .select_from(DocumentVersion)
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(Document.bank_id == current_admin.bank_id)
    ) or 0

    chunks_count = db.scalar(
        select(func.count())
        .select_from(Chunk)
        .join(
            DocumentVersion,
            DocumentVersion.id == Chunk.document_version_id,
        )
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(Document.bank_id == current_admin.bank_id)
    ) or 0

    embeddings_count = db.scalar(
        select(func.count())
        .select_from(ChunkEmbedding)
        .join(Chunk, Chunk.id == ChunkEmbedding.chunk_id)
        .join(
            DocumentVersion,
            DocumentVersion.id == Chunk.document_version_id,
        )
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(Document.bank_id == current_admin.bank_id)
    ) or 0

    return {
        "documents_count": documents_count,
        "versions_count": versions_count,
        "chunks_count": chunks_count,
        "embeddings_count": embeddings_count,
    }

MAX_PDF_SIZE = 20 * 1024 * 1024
UPLOAD_DIRECTORY = Path(__file__).resolve().parents[4] / "storage" / "uploads"


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentResponse]:
    """List documents belonging to the authenticated admin's bank."""
    documents = db.scalars(
        select(Document)
        .where(Document.bank_id == current_admin.bank_id)
        .options(selectinload(Document.versions))
        .order_by(Document.created_at.desc())
    ).all()

    return [
        DocumentResponse.model_validate(document)
        for document in documents
    ]


@router.post(
    "/documents/upload",
    response_model=DocumentIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=255)],
    category: Annotated[str, Form(min_length=1, max_length=100)],
    effective_from: Annotated[date, Form()],
    language: Annotated[str, Form(min_length=2, max_length=10)] = "fr",
    effective_until: Annotated[date | None, Form()] = None,
    description: Annotated[str | None, Form(max_length=1000)] = None,
) -> DocumentIngestionResponse:
    """Upload and ingest a PDF for the authenticated admin's bank."""
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted.",
        )

    if not title.strip() or not category.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Title and category cannot be empty.",
        )

    if effective_until is not None and effective_until < effective_from:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End date cannot be earlier than start date.",
        )

    content = file.file.read(MAX_PDF_SIZE + 1)

    if len(content) > MAX_PDF_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF file exceeds the 20 MB limit.",
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file signature.",
        )

    UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)
    file_path = UPLOAD_DIRECTORY / f"{uuid4().hex}.pdf"

    try:
        file_path.write_bytes(content)

        result = ingestion_service.ingest_pdf(
            db=db,
            bank_id=current_admin.bank_id,
            file_path=file_path,
            title=title.strip(),
            category=category.strip(),
            effective_from=effective_from,
            effective_until=effective_until,
            language=language.strip().lower(),
            description=description.strip() if description else None,
        )

        return DocumentIngestionResponse(
            document_id=result.document_id,
            document_version_id=result.document_version_id,
            version_number=result.version_number,
            file_hash=result.file_hash,
            pages_count=result.pages_count,
            chunks_count=result.chunks_count,
            embeddings_count=result.embeddings_count,
            status=DocumentStatus.READY,
        )

    except ValueError as exc:
        db.rollback()
        version = db.scalar(
            select(DocumentVersion).where(
                DocumentVersion.file_path == str(file_path.resolve())
            )
        )
        if version is None:
            file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        db.rollback()
        version = db.scalar(
            select(DocumentVersion).where(
                DocumentVersion.file_path == str(file_path.resolve())
            )
        )
        if version is None:
            file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PDF ingestion failed. Check the backend logs.",
        ) from exc

    finally:
        file.file.close()

@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: uuid.UUID,
    current_admin: Annotated[User, Depends(get_current_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    """Delete a document and all its associated data."""

    document = db.scalar(
        select(Document)
        .where(
            Document.id == document_id,
            Document.bank_id == current_admin.bank_id,
        )
        .options(selectinload(Document.versions))
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    file_paths = [
        Path(version.file_path)
        for version in document.versions
        if version.file_path
    ]

    db.delete(document)
    db.commit()

    upload_directory = UPLOAD_DIRECTORY.resolve()

    for file_path in file_paths:
        resolved_path = file_path.resolve()

        if (
            resolved_path.parent == upload_directory
            and resolved_path.suffix.lower() == ".pdf"
        ):
            resolved_path.unlink(missing_ok=True)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
