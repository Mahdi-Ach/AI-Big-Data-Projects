from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.generation import AnswerCitation


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=2000)
    bank_name: str | None = Field(default=None, max_length=150)
    category: str | None = Field(default=None, max_length=100)
    language: str | None = Field(default=None, max_length=10)
    effective_at: datetime | None = None
    top_k: int = Field(default=5, ge=1, le=10)
    candidate_k: int = Field(default=20, ge=1, le=100)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be empty.")
        return value

    @field_validator("effective_at")
    @classmethod
    def validate_effective_at(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("effective_at must be timezone-aware.")
        return value

    @model_validator(mode="after")
    def validate_candidate_k(self) -> "ChatRequest":
        if self.candidate_k < self.top_k:
            raise ValueError("candidate_k must be greater than or equal to top_k.")
        return self


class ChatResponse(BaseModel):
    answer: str
    abstained: bool
    citations: list[AnswerCitation] = Field(default_factory=list)
    retrieval_count: int = Field(ge=0)


class ChatError(BaseModel):
    detail: str
