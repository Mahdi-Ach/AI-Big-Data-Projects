from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.retrieval.hybrid_search import HybridSearchResult
from app.retrieval.reranker import (
    CrossEncoderReranker,
    RerankedSearchResult,
)


class FakeCrossEncoder:
    def __init__(self, scores: list[float]) -> None:
        self.scores = scores
        self.received_pairs = []
        self.received_kwargs = {}

    def predict(self, sentences, **kwargs):
        self.received_pairs = sentences
        self.received_kwargs = kwargs
        return self.scores


def make_candidate(content: str, rrf_score: float = 0.02) -> HybridSearchResult:
    return HybridSearchResult(
        chunk_id=uuid4(),
        content=content,
        chunk_index=0,
        page_number=1,
        document_id=uuid4(),
        bank_name="Test Bank",
        title="Test document",
        category="fees",
        language="fr",
        source_url=None,
        version_id=uuid4(),
        version_number=1,
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_until=None,
        rrf_score=rrf_score,
        vector_rank=1,
        lexical_rank=1,
        similarity_score=0.8,
        lexical_score=0.1,
    )


def test_reranker_orders_candidates_by_score() -> None:
    candidates = [
        make_candidate("Informations sur les cartes."),
        make_candidate("Frais de tenue de compte."),
        make_candidate("Conditions de crédit."),
    ]
    model = FakeCrossEncoder([0.2, 0.9, -0.1])
    reranker = CrossEncoderReranker(model=model)

    results = reranker.rerank_chunks("Quels sont les frais ?", candidates)

    assert [item.result.content for item in results] == [
        "Frais de tenue de compte.",
        "Informations sur les cartes.",
        "Conditions de crédit.",
    ]
    assert [item.rerank_score for item in results] == [0.9, 0.2, -0.1]


def test_reranker_returns_only_top_k() -> None:
    candidates = [
        make_candidate("Premier."),
        make_candidate("Deuxième."),
        make_candidate("Troisième."),
    ]
    model = FakeCrossEncoder([0.2, 0.9, 0.5])
    reranker = CrossEncoderReranker(model=model)

    results = reranker.rerank_chunks("Question", candidates, top_k=2)

    assert len(results) == 2
    assert results[0].result.content == "Deuxième."
    assert results[1].result.content == "Troisième."


def test_reranker_preserves_original_result_metadata() -> None:
    candidate = make_candidate("Frais de compte.")
    model = FakeCrossEncoder([0.75])
    reranker = CrossEncoderReranker(model=model)

    results = reranker.rerank_chunks("Question", [candidate])

    assert isinstance(results[0], RerankedSearchResult)
    assert results[0].result is candidate
    assert results[0].result.chunk_id == candidate.chunk_id
    assert results[0].result.rrf_score == candidate.rrf_score
    assert results[0].rerank_score == 0.75


def test_reranker_sends_query_and_content_to_model() -> None:
    candidate = make_candidate("Les frais sont prélevés chaque mois.")
    model = FakeCrossEncoder([0.8])
    reranker = CrossEncoderReranker(model=model)

    reranker.rerank_chunks("Quels sont les frais ?", [candidate])

    assert model.received_pairs == [
        ("Quels sont les frais ?", "Les frais sont prélevés chaque mois.")
    ]
    assert model.received_kwargs["batch_size"] == 16
    assert model.received_kwargs["show_progress_bar"] is False


def test_reranker_returns_empty_list_without_loading_model() -> None:
    reranker = CrossEncoderReranker()

    assert reranker.rerank_chunks("Question", []) == []
    assert reranker._model is None


@pytest.mark.parametrize("query", ["", " ", "\n"])
def test_reranker_rejects_empty_query(query: str) -> None:
    reranker = CrossEncoderReranker(model=FakeCrossEncoder([]))

    with pytest.raises(ValueError, match="query must not be empty"):
        reranker.rerank_chunks(query, [])


def test_reranker_rejects_invalid_top_k() -> None:
    reranker = CrossEncoderReranker(model=FakeCrossEncoder([0.5]))

    with pytest.raises(ValueError, match="top_k must be greater than zero"):
        reranker.rerank_chunks("Question", [make_candidate("Texte")], top_k=0)


@pytest.mark.parametrize(
    ("batch_size", "max_length"),
    [(0, 512), (16, 0)],
)
def test_reranker_rejects_invalid_configuration(
    batch_size: int,
    max_length: int,
) -> None:
    with pytest.raises(ValueError):
        CrossEncoderReranker(
            batch_size=batch_size,
            max_length=max_length,
        )


def test_reranker_rejects_unexpected_number_of_scores() -> None:
    candidates = [make_candidate("Premier."), make_candidate("Deuxième.")]
    reranker = CrossEncoderReranker(model=FakeCrossEncoder([0.5]))

    with pytest.raises(ValueError, match="unexpected number of scores"):
        reranker.rerank_chunks("Question", candidates)


@pytest.mark.parametrize("score", [float("nan"), float("inf"), float("-inf")])
def test_reranker_rejects_non_finite_scores(score: float) -> None:
    reranker = CrossEncoderReranker(model=FakeCrossEncoder([score]))

    with pytest.raises(ValueError, match="non-finite score"):
        reranker.rerank_chunks("Question", [make_candidate("Texte")])
