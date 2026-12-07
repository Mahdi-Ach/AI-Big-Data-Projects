from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GeneratedAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answerable: bool
    answer: str
    citation_ids: list[str] = Field(default_factory=list)


class AnswerCitation(BaseModel):
    source_id: str
    chunk_id: UUID
    document_id: UUID
    bank_name: str
    title: str
    page_number: int | None
    version_number: int
    effective_from: datetime
    effective_until: datetime | None
    source_url: str | None


class GenerationResult(BaseModel):
    answer: str
    abstained: bool
    citations: list[AnswerCitation] = Field(default_factory=list)
