from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import DocumentStatus


class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version_number: int
    language: str
    effective_from: date
    effective_until: date | None
    status: DocumentStatus
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    category: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    versions: list[DocumentVersionResponse]

class DocumentIngestionResponse(BaseModel):
    document_id: UUID
    document_version_id: UUID
    version_number: int
    file_hash: str
    pages_count: int
    chunks_count: int
    embeddings_count: int
    status: DocumentStatus
