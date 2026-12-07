from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.retrieval.hybrid_search import fuse_search_results
from app.retrieval.lexical_search import LexicalSearchResult
from app.retrieval.vector_search import VectorSearchResult


def make_vector_result(chunk_id=None):
    return VectorSearchResult(
        chunk_id=chunk_id or uuid4(),
        content="Contenu de test",
        chunk_index=0,
        page_number=1,
        document_id=uuid4(),
        bank_name="Test Bank",
        title="Document de test",
        category="tariffs",
        language="fr",
        source_url=None,
        version_id=uuid4(),
        version_number=1,
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_until=None,
        cosine_distance=0.1,
        similarity_score=0.9,
    )


def make_lexical_result(chunk_id):
    return LexicalSearchResult(
        chunk_id=chunk_id,
        content="Contenu de test",
        chunk_index=0,
        page_number=1,
        document_id=uuid4(),
        bank_name="Test Bank",
        title="Document de test",
        category="tariffs",
        language="fr",
        source_url=None,
        version_id=uuid4(),
        version_number=1,
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_until=None,
        rank_score=0.5,
    )


def test_rrf_score_uses_reciprocal_ranks():
    first = make_vector_result()
    second = make_vector_result()

    results = fuse_search_results(
        [first, second],
        [],
        rrf_k=60,
    )

    assert results[0].chunk_id == first.chunk_id
    assert results[0].rrf_score == pytest.approx(1 / 61)
    assert results[1].rrf_score == pytest.approx(1 / 62)


def test_shared_result_gets_score_from_both_searches():
    vector_result = make_vector_result()
    lexical_result = make_lexical_result(vector_result.chunk_id)

    results = fuse_search_results(
        [vector_result],
        [lexical_result],
        rrf_k=60,
    )

    assert len(results) == 1
    assert results[0].vector_rank == 1
    assert results[0].lexical_rank == 1
    assert results[0].rrf_score == pytest.approx(2 / 61)
    assert results[0].similarity_score == 0.9
    assert results[0].lexical_score == 0.5


def test_fusion_combines_distinct_results():
    vector_result = make_vector_result()
    lexical_result = make_lexical_result(uuid4())

    results = fuse_search_results(
        [vector_result],
        [lexical_result],
    )

    assert len(results) == 2
    assert {result.chunk_id for result in results} == {
        vector_result.chunk_id,
        lexical_result.chunk_id,
    }


def test_fusion_respects_top_k():
    results = fuse_search_results(
        [make_vector_result() for _ in range(5)],
        [],
        top_k=2,
    )

    assert len(results) == 2


def test_fusion_returns_empty_list_when_no_results():
    assert fuse_search_results([], []) == []


@pytest.mark.parametrize("top_k", [0, -1])
def test_fusion_rejects_invalid_top_k(top_k):
    with pytest.raises(ValueError, match="top_k"):
        fuse_search_results([], [], top_k=top_k)


@pytest.mark.parametrize("rrf_k", [0, -1])
def test_fusion_rejects_invalid_rrf_k(rrf_k):
    with pytest.raises(ValueError, match="rrf_k"):
        fuse_search_results([], [], rrf_k=rrf_k)
