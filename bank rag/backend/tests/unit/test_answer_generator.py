from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.generation.answer_generator import (
    ABSTENTION_MESSAGE,
    AnswerGenerator,
    GenerationValidationError,
)
from app.retrieval.hybrid_search import HybridSearchResult
from app.retrieval.reranker import RerankedSearchResult


class FakeOllamaClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = []

    def chat(self, messages, *, temperature=0.1):
        self.calls.append({"messages": messages, "temperature": temperature})
        return self.response


@pytest.fixture
def candidate():
    now = datetime(2026, 1, 1, tzinfo=UTC)

    result = HybridSearchResult(
        chunk_id=uuid4(),
        content="Les frais de tenue de compte sont de 5 euros par mois.",
        chunk_index=0,
        page_number=3,
        document_id=uuid4(),
        bank_name="Banque Exemple",
        title="Tarification des comptes",
        category="tariffs",
        language="fr",
        source_url="https://example.com/tariffs.pdf",
        version_id=uuid4(),
        version_number=2,
        effective_from=now,
        effective_until=None,
        rrf_score=0.03,
        vector_rank=1,
        lexical_rank=1,
        similarity_score=0.9,
        lexical_score=0.1,
    )

    return RerankedSearchResult(result=result, rerank_score=4.5)


def test_generate_returns_answer_with_verified_citation(candidate):
    client = FakeOllamaClient(
        '{"answerable": true, '
        '"answer": "Les frais sont de 5 euros par mois.", '
        '"citation_ids": ["C1"]}'
    )
    generator = AnswerGenerator(client)

    result = generator.generate(
        "Quels sont les frais mensuels ?",
        [candidate],
    )

    assert result.abstained is False
    assert result.answer == "Les frais sont de 5 euros par mois."
    assert len(result.citations) == 1

    citation = result.citations[0]
    assert citation.source_id == "C1"
    assert citation.chunk_id == candidate.result.chunk_id
    assert citation.document_id == candidate.result.document_id
    assert citation.title == "Tarification des comptes"
    assert citation.page_number == 3
    assert citation.version_number == 2
    assert citation.source_url == "https://example.com/tariffs.pdf"


def test_empty_candidates_abstain_without_calling_ollama():
    client = FakeOllamaClient("{}")
    generator = AnswerGenerator(client)

    result = generator.generate("Question bancaire ?", [])

    assert result.abstained is True
    assert result.answer == ABSTENTION_MESSAGE
    assert result.citations == []
    assert client.calls == []


def test_unanswerable_response_returns_abstention(candidate):
    client = FakeOllamaClient('{"answerable": false, "answer": "", "citation_ids": []}')
    generator = AnswerGenerator(client)

    result = generator.generate("Question ?", [candidate])

    assert result.abstained is True
    assert result.answer == ABSTENTION_MESSAGE
    assert result.citations == []


def test_unknown_citation_id_is_rejected(candidate):
    client = FakeOllamaClient('{"answerable": true, "answer": "Réponse", "citation_ids": ["C99"]}')
    generator = AnswerGenerator(client)

    with pytest.raises(GenerationValidationError, match="unknown citation"):
        generator.generate("Question ?", [candidate])


def test_duplicate_citation_ids_are_rejected(candidate):
    client = FakeOllamaClient(
        '{"answerable": true, "answer": "Réponse", "citation_ids": ["C1", "C1"]}'
    )
    generator = AnswerGenerator(client)

    with pytest.raises(GenerationValidationError, match="duplicate"):
        generator.generate("Question ?", [candidate])


def test_invalid_json_is_rejected(candidate):
    client = FakeOllamaClient("This is not JSON")
    generator = AnswerGenerator(client)

    with pytest.raises(GenerationValidationError, match="invalid answer"):
        generator.generate("Question ?", [candidate])


def test_answerable_response_without_answer_abstains(candidate):
    client = FakeOllamaClient('{"answerable": true, "answer": "  ", "citation_ids": ["C1"]}')
    generator = AnswerGenerator(client)

    result = generator.generate("Question ?", [candidate])

    assert result.abstained is True
    assert result.citations == []


def test_empty_query_is_rejected():
    client = FakeOllamaClient("{}")
    generator = AnswerGenerator(client)

    with pytest.raises(ValueError, match="query"):
        generator.generate("   ", [])


def test_generator_passes_question_and_context_to_client(candidate):
    client = FakeOllamaClient('{"answerable": true, "answer": "5 euros.", "citation_ids": ["C1"]}')
    generator = AnswerGenerator(client, temperature=0.2)

    generator.generate("Quels sont les frais ?", [candidate])

    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["temperature"] == 0.2

    messages = call["messages"]
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "Quels sont les frais ?" in messages[1]["content"]
    assert "C1" in messages[1]["content"]
    assert candidate.result.content in messages[1]["content"]


def test_generated_answer_rejects_unexpected_json_fields(candidate):
    client = FakeOllamaClient(
        '{"answerable": true, "answer": "Réponse", "citation_ids": ["C1"], "extra": "forbidden"}'
    )
    generator = AnswerGenerator(client)

    with pytest.raises(GenerationValidationError):
        generator.generate("Question ?", [candidate])
