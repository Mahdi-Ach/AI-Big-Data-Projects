
import uuid

from pydantic import BaseModel, Field

from app.schemas.generation import SourceReference


class ChatRequest(BaseModel):
    """Request payload for the banking chat endpoint."""

    question: str = Field(min_length=1, max_length=2000)
    bank_id: uuid.UUID


class ChatResponse(BaseModel):
    """Response payload returned by the banking chat endpoint."""

    answer: str
    model: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    sources: list[SourceReference] = Field(default_factory=list)
