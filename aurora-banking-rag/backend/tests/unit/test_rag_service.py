
import uuid
from datetime import date
from typing import cast
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.schemas.generation import GenerationResult
from app.services.rag_service import answer_question


def create_mock_session() -> Session:
    return cast(Session, MagicMock(spec=Session))


def create_chunk(content: str, index: int) -> Chunk:
    return Chunk(
        id=uuid.uuid4(),
        content=content,
        page_number=index + 1,
        chunk_index=index,
        token_count=10,
    )


@patch("app.services.rag_service.generation_service.generate")
@patch("app.services.rag_service.retrieve_relevant_chunks")
def test_answer_question_runs_retrieval_and_generation(
    mock_retrieve,
    mock_generate,
) -> None:
    bank_id = uuid.uuid4()
    chunk = create_chunk(
        "Les frais de tenue de compte sont gratuits.",
        0,
    )

    expected_result = GenerationResult(
        answer="Les frais de tenue de compte sont gratuits.",
        model="qwen2.5:3b",
    )

    mock_retrieve.return_value = [(chunk, 0.95)]
    mock_generate.return_value = expected_result

    result = answer_question(
        db=create_mock_session(),
        question="Quels sont les frais de tenue de compte ?",
        bank_id=bank_id,
        top_k=5,
        candidate_k=20,
    )

    mock_retrieve.assert_called_once()
    mock_generate.assert_called_once_with(
        question="Quels sont les frais de tenue de compte ?",
        chunks=[chunk],
    )

    assert result == expected_result


@patch("app.services.rag_service.generation_service.generate")
@patch("app.services.rag_service.retrieve_relevant_chunks")
def test_answer_question_limits_context_to_three_chunks_by_default(
    mock_retrieve,
    mock_generate,
) -> None:
    chunks = [
        create_chunk(f"Contenu {index}", index)
        for index in range(5)
    ]

    mock_retrieve.return_value = [
        (chunk, 1.0 - index * 0.1)
        for index, chunk in enumerate(chunks)
    ]

    answer_question(
        db=create_mock_session(),
        question="Question bancaire",
        bank_id=uuid.uuid4(),
    )

    mock_generate.assert_called_once_with(
        question="Question bancaire",
        chunks=chunks[:3],
    )


@patch("app.services.rag_service.generation_service.generate")
@patch("app.services.rag_service.retrieve_relevant_chunks")
def test_answer_question_respects_custom_context_limit(
    mock_retrieve,
    mock_generate,
) -> None:
    chunks = [
        create_chunk(f"Contenu {index}", index)
        for index in range(5)
    ]

    mock_retrieve.return_value = [
        (chunk, 1.0 - index * 0.1)
        for index, chunk in enumerate(chunks)
    ]

    answer_question(
        db=create_mock_session(),
        question="Question bancaire",
        bank_id=uuid.uuid4(),
        max_context_chunks=2,
    )

    mock_generate.assert_called_once_with(
        question="Question bancaire",
        chunks=chunks[:2],
    )


@pytest.mark.parametrize("max_context_chunks", [0, -1])
def test_answer_question_rejects_invalid_context_limit(
    max_context_chunks: int,
) -> None:
    with patch(
        "app.services.rag_service.retrieve_relevant_chunks"
    ) as mock_retrieve:
        with pytest.raises(ValueError, match="must be positive"):
            answer_question(
                db=create_mock_session(),
                question="Question bancaire",
                bank_id=uuid.uuid4(),
                max_context_chunks=max_context_chunks,
            )

    mock_retrieve.assert_not_called()


@patch("app.services.rag_service.generation_service.generate")
@patch("app.services.rag_service.retrieve_relevant_chunks")
def test_answer_question_handles_empty_retrieval(
    mock_retrieve,
    mock_generate,
) -> None:
    mock_retrieve.return_value = []

    answer_question(
        db=create_mock_session(),
        question="Question bancaire",
        bank_id=uuid.uuid4(),
    )

    mock_generate.assert_called_once_with(
        question="Question bancaire",
        chunks=[],
    )
@patch("app.services.rag_service.generation_service.generate")
@patch("app.services.rag_service.retrieve_relevant_chunks")
def test_answer_question_filters_requested_year(
    mock_retrieve,
    mock_generate,
) -> None:
    answer_question(
        db=create_mock_session(),
        question="Quels sont les frais de tenue de compte en 2025 ?",
        bank_id=uuid.uuid4(),
    )

    kwargs = mock_retrieve.call_args.kwargs

    assert kwargs["period_start"] == date(2025, 1, 1)
    assert kwargs["period_end"] == date(2025, 12, 31)
    assert kwargs["as_of"] is None
