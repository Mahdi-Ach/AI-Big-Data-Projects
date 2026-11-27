
from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000
    )
    document_mode: str = "all"
    reference_date: date | None = None
    conversation_id: UUID | None = None


class SourceResponse(BaseModel):
    source: str
    page: int | str | None = None
    document_version: str | None = None


class ChatResponse(BaseModel):
    conversation_id: UUID
    answer: str
    sources: list[dict] = Field(default_factory=list)
    retrieved_sources: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    citation_missing: bool = False
    invalid_citations: list[str] = Field(default_factory=list)
    context_size: int = 0
