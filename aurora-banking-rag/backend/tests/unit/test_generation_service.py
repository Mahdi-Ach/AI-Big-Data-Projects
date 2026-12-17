
import uuid
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock, patch

import httpx
import pytest

from app.generation.generation_service import (
    ABSTENTION_MESSAGE,
    GenerationService,
    _is_abstention,
)
from app.models.chunk import Chunk
from app.models.enums import ContentType


def create_chunk() -> Chunk:
    """Create a chunk with its document relationships."""
    bank = SimpleNamespace(name="Banque Aurore")

    document = SimpleNamespace(
        id=uuid.uuid4(),
        title="Tarifs particuliers 2025",
        category="tariffs",
        bank=bank,
    )

    document_version = SimpleNamespace(
        document=document,
        version_number=1,
    )

    return cast(
        Chunk,
        SimpleNamespace(
            content="Les frais de tenue de compte sont gratuits.",
            page_number=2,
            content_type=ContentType.TEXT,
            document_version=document_version,
        ),
    )


def test_generate_rejects_empty_question() -> None:
    service = GenerationService()

    with pytest.raises(ValueError, match="Question cannot be empty"):
        service.generate("   ", [create_chunk()])


def test_generate_returns_abstention_without_chunks() -> None:
    service = GenerationService()

    result = service.generate(
        question="Quels sont les frais de compte ?",
        chunks=[],
    )

    assert result.answer == ABSTENTION_MESSAGE
    assert result.model == service.model
    assert result.sources == []


@patch("app.generation.generation_service.httpx.Client")
def test_generate_returns_answer_and_sources(mock_client: Mock) -> None:
    service = GenerationService()
    chunk = create_chunk()

    mock_response = Mock()
    mock_response.json.return_value = {
        "message": {"content": "Les frais de tenue de compte sont gratuits."},
        "prompt_eval_count": 120,
        "eval_count": 25,
    }

    mock_client.return_value.__enter__.return_value.post.return_value = mock_response

    result = service.generate(
        question="Quels sont les frais de tenue de compte ?",
        chunks=[chunk],
    )

    assert result.answer == "Les frais de tenue de compte sont gratuits."
    assert result.model == service.model
    assert result.prompt_tokens == 120
    assert result.completion_tokens == 25

    assert len(result.sources) == 1
    assert result.sources[0].bank_name == "Banque Aurore"
    assert result.sources[0].document_title == "Tarifs particuliers 2025"
    assert result.sources[0].page_number == 2

    mock_response.raise_for_status.assert_called_once()


@patch("app.generation.generation_service.httpx.Client")
def test_generate_rejects_empty_model_response(mock_client: Mock) -> None:
    service = GenerationService()

    mock_response = Mock()
    mock_response.json.return_value = {
        "message": {"content": "   "},
    }

    mock_client.return_value.__enter__.return_value.post.return_value = mock_response

    with pytest.raises(ValueError, match="empty response"):
        service.generate(
            question="Question de test",
            chunks=[create_chunk()],
        )


@patch("app.generation.generation_service.httpx.Client")
def test_generate_propagates_http_errors(mock_client: Mock) -> None:
    service = GenerationService()

    mock_response = Mock()
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Server error",
        request=Mock(),
        response=Mock(),
    )

    mock_client.return_value.__enter__.return_value.post.return_value = mock_response

    with pytest.raises(httpx.HTTPStatusError):
        service.generate(
            question="Question de test",
            chunks=[create_chunk()],
        )
@pytest.mark.parametrize(
    "answer",
    [
        "Je ne peux pas fournir une reponse factuelle a cette question.",
        "Je ne dispose pas des informations necessaires pour repondre.",
        "Il n'y a pas de donnees sur ce sujet dans les sources fournies.",
        "Je ne trouve pas cette information dans les documents bancaires disponibles.",
    ],
)
def test_is_abstention_recognizes_refusal_patterns(answer: str) -> None:
    assert _is_abstention(answer) is True