from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.embeddings.embedding_generator import EMBEDDING_DIMENSION
from app.retrieval.vector_search import (
    build_vector_search_statement,
    search_similar_chunks,
)


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, rows):
        self.rows = rows
        self.statement = None

    def execute(self, statement):
        self.statement = statement
        return FakeResult(self.rows)


def valid_embedding():
    return [0.01] * EMBEDDING_DIMENSION


def test_build_statement_uses_cosine_distance():
    statement = build_vector_search_statement(valid_embedding())
    sql = str(statement.compile(dialect=postgresql.dialect()))

    assert "chunk_embeddings.embedding <=> " in sql
    assert "ORDER BY" in sql
    assert "LIMIT" in sql


def test_build_statement_applies_filters():
    effective_at = datetime(2026, 5, 1, tzinfo=UTC)

    statement = build_vector_search_statement(
        valid_embedding(),
        top_k=10,
        bank_name="Test Bank",
        category="tariffs",
        language="fr",
        effective_at=effective_at,
    )

    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled)

    assert "documents.bank_name" in sql
    assert "documents.category" in sql
    assert "documents.language" in sql
    assert "document_versions.effective_from" in sql
    assert "document_versions.effective_until" in sql
    assert compiled.params["param_1"] == 10


@pytest.mark.parametrize(
    "embedding",
    [
        [],
        [0.1],
        [float("nan")] * EMBEDDING_DIMENSION,
        [float("inf")] * EMBEDDING_DIMENSION,
    ],
)
def test_rejects_invalid_query_embedding(embedding):
    with pytest.raises(ValueError):
        build_vector_search_statement(embedding)


def test_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k"):
        build_vector_search_statement(valid_embedding(), top_k=0)


def test_rejects_naive_effective_at():
    with pytest.raises(ValueError, match="timezone-aware"):
        build_vector_search_statement(
            valid_embedding(),
            effective_at=datetime(2026, 5, 1),
        )


def test_search_returns_ranked_result_with_score():
    chunk_id = uuid4()
    document_id = uuid4()
    version_id = uuid4()
    effective_from = datetime(2026, 1, 1, tzinfo=UTC)

    row = (
        chunk_id,
        "Les frais de tenue de compte sont de 2 euros.",
        0,
        1,
        document_id,
        "Test Bank",
        "Tarifs bancaires",
        "tariffs",
        "fr",
        "https://example.com/tariffs.pdf",
        version_id,
        1,
        effective_from,
        None,
        0.15,
    )

    session = FakeSession([row])

    results = search_similar_chunks(session, valid_embedding())

    assert len(results) == 1
    assert results[0].chunk_id == chunk_id
    assert results[0].document_id == document_id
    assert results[0].version_id == version_id
    assert results[0].content == row[1]
    assert results[0].cosine_distance == 0.15
    assert results[0].similarity_score == pytest.approx(0.85)
    assert session.statement is not None


def test_search_returns_empty_list_when_no_match():
    session = FakeSession([])

    results = search_similar_chunks(session, valid_embedding())

    assert results == []
