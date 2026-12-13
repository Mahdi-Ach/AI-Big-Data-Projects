
from pydantic import BaseModel, Field


class SourceReference(BaseModel):
    """Reference to a retrieved document chunk."""

    bank_name: str
    document_title: str
    document_category: str
    version_number: int
    page_number: int
    content_type: str


class GenerationResult(BaseModel):
    """Result returned by the LLM generation service."""

    answer: str = Field(min_length=1)
    model: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    sources: list[SourceReference] = Field(default_factory=list)
