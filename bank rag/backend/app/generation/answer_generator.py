from typing import Protocol

from pydantic import ValidationError

from app.generation.prompt_builder import build_generation_messages
from app.retrieval.reranker import RerankedSearchResult
from app.schemas.generation import (
    AnswerCitation,
    GeneratedAnswer,
    GenerationResult,
)

ABSTENTION_MESSAGE = (
    "Je ne dispose pas d'informations suffisantes dans les documents "
    "disponibles pour répondre à cette question."
)


class ChatClient(Protocol):
    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.1,
    ) -> str: ...


class GenerationError(RuntimeError):
    pass


class GenerationValidationError(GenerationError):
    pass


class AnswerGenerator:
    def __init__(
        self,
        client: ChatClient,
        *,
        temperature: float = 0.1,
    ) -> None:
        if not 0 <= temperature <= 2:
            raise ValueError("temperature must be between 0 and 2.")

        self.client = client
        self.temperature = temperature

    def generate(
        self,
        query: str,
        candidates: list[RerankedSearchResult],
    ) -> GenerationResult:
        if not query.strip():
            raise ValueError("query must not be empty.")

        if not candidates:
            return GenerationResult(
                answer=ABSTENTION_MESSAGE,
                abstained=True,
            )

        messages, source_map = build_generation_messages(query, candidates)
        raw_response = self.client.chat(
            messages,
            temperature=self.temperature,
        )

        try:
            generated = GeneratedAnswer.model_validate_json(raw_response)
        except ValidationError as exc:
            raise GenerationValidationError(
                "The LLM returned an invalid answer structure."
            ) from exc

        if not generated.answerable:
            return GenerationResult(
                answer=ABSTENTION_MESSAGE,
                abstained=True,
            )

        if not generated.answer.strip() or not generated.citation_ids:
            return GenerationResult(
                answer=ABSTENTION_MESSAGE,
                abstained=True,
            )

        if len(set(generated.citation_ids)) != len(generated.citation_ids):
            raise GenerationValidationError("The LLM returned duplicate citation IDs.")

        unknown_ids = set(generated.citation_ids) - set(source_map)
        if unknown_ids:
            raise GenerationValidationError(
                f"The LLM returned unknown citation IDs: {sorted(unknown_ids)}"
            )

        citations: list[AnswerCitation] = []
        for source_id in generated.citation_ids:
            result = source_map[source_id].result
            citations.append(
                AnswerCitation(
                    source_id=source_id,
                    chunk_id=result.chunk_id,
                    document_id=result.document_id,
                    bank_name=result.bank_name,
                    title=result.title,
                    page_number=result.page_number,
                    version_number=result.version_number,
                    effective_from=result.effective_from,
                    effective_until=result.effective_until,
                    source_url=result.source_url,
                )
            )

        return GenerationResult(
            answer=generated.answer.strip(),
            abstained=False,
            citations=citations,
        )
