
import uuid
from unittest.mock import Mock

import pytest

from app.models.chunk import Chunk
from app.retrieval.retrieval_service import retrieve_relevant_chunks


def create_chunk(content: str) -> Chunk:
    return Chunk(
        id=uuid.uuid4(),
        content=content,
        chunk_index=0,
        page_number=1,
        token_count=5,
    )



def test_retrieval_service_runs_hybrid_search_and_reranker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chunk_a = create_chunk("Frais de tenue de compte gratuits.")
    chunk_b = create_chunk("Carte bancaire à 42 euros.")

    hybrid_mock = Mock(return_value=[(chunk_a, 0.03), (chunk_b, 0.02)])
    reranker_mock = Mock(return_value=[(chunk_b, 0.9), (chunk_a, 0.7)])

    monkeypatch.setattr(
        "app.retrieval.retrieval_service.hybrid_search",
        hybrid_mock,
    )
    monkeypatch.setattr(
        "app.retrieval.retrieval_service.reranker_service.rerank",
        reranker_mock,
    )

    db = Mock()
    bank_id = uuid.uuid4()

    results = retrieve_relevant_chunks(
        db=db,
        query="Quel est le prix de la carte bancaire ?",
        bank_id=bank_id,
        top_k=2,
        candidate_k=10,
    )

    assert [chunk.id for chunk, _ in results] == [
        chunk_b.id,
        chunk_a.id,
    ]
    assert [score for _, score in results] == [0.9, 0.7]

    hybrid_mock.assert_called_once()
    reranker_mock.assert_called_once_with(
        query="Quel est le prix de la carte bancaire ?",
        chunks=[chunk_a, chunk_b],
        top_k=2,
    )


def test_retrieval_service_skips_reranker_when_no_candidates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    hybrid_mock = Mock(return_value=[])
    reranker_mock = Mock()

    monkeypatch.setattr(
        "app.retrieval.retrieval_service.hybrid_search",
        hybrid_mock,
    )
    monkeypatch.setattr(
        "app.retrieval.retrieval_service.reranker_service.rerank",
        reranker_mock,
    )

    results = retrieve_relevant_chunks(
        db=Mock(),
        query="Question sans résultat",
        bank_id=uuid.uuid4(),
    )

    assert results == []
    reranker_mock.assert_not_called()


def test_retrieval_service_returns_empty_for_invalid_inputs() -> None:
    results = retrieve_relevant_chunks(
        db=Mock(),
        query="   ",
        bank_id=uuid.uuid4(),
    )

    assert results == []
