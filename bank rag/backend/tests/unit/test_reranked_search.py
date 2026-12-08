from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.retrieval.hybrid_search import HybridSearchResult
from app.retrieval.reranked_search import search_reranked_chunks
from app.retrieval.reranker import CrossEncoderReranker


class FakeCrossEncoder:
    def predict(self, sentences, **kwargs):
        return [0.2, 0.9]


def make_candidate(content: str) -> HybridSearchResult:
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
        rrf_score=0.02,
        vector_rank=1,
        lexical_rank=1,
        similarity_score=0.8,
        lexical_score=0.1,
    )


def test_search_reranked_chunks_combines_hybrid_and_reranker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    candidates = [
        make_candidate("Informations sur les cartes."),
        make_candidate("Frais de tenue de compte."),
    ]
    captured = {}

    def fake_hybrid_search(session, query, query_embedding, **kwargs):
        captured["session"] = session
        captured["query"] = query
        captured["query_embedding"] = query_embedding
        captured["kwargs"] = kwargs
        return candidates

    monkeypatch.setattr(
        "app.retrieval.reranked_search.search_hybrid_chunks",
        fake_hybrid_search,
    )

    reranker = CrossEncoderReranker(model=FakeCrossEncoder())
    results = search_reranked_chunks(
        session=None,  # type: ignore[arg-type]
        query="Quels sont les frais ?",
        query_embedding=[0.1] * 384,
        reranker=reranker,
        top_k=1,
        candidate_k=2,
        lexical_query="frais OR compte",
        bank_name="Test Bank",
        language="fr",
    )

    assert len(results) == 1
    assert results[0].result.content == "Frais de tenue de compte."
    assert results[0].rerank_score == 0.9
    assert captured["query"] == "Quels sont les frais ?"
    assert captured["query_embedding"] == [0.1] * 384
    assert captured["kwargs"]["top_k"] == 2
    assert captured["kwargs"]["candidate_k"] == 2
    assert captured["kwargs"]["lexical_query"] == "frais OR compte"
    assert captured["kwargs"]["bank_name"] == "Test Bank"
    assert captured["kwargs"]["language"] == "fr"


def test_search_reranked_chunks_rejects_candidate_k_below_top_k() -> None:
    reranker = CrossEncoderReranker(model=FakeCrossEncoder())

    with pytest.raises(ValueError, match="candidate_k must be greater than"):
        search_reranked_chunks(
            session=None,  # type: ignore[arg-type]
            query="Question",
            query_embedding=[0.1] * 384,
            reranker=reranker,
            top_k=5,
            candidate_k=3,
        )
