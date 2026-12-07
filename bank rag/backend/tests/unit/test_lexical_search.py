from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.retrieval.lexical_search import (
    build_lexical_search_statement,
    search_lexical_chunks,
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


def test_build_statement_uses_full_text_search():
    statement = build_lexical_search_statement("frais de tenue de compte")
    sql = str(statement.compile(dialect=postgresql.dialect()))

    assert "websearch_to_tsquery" in sql
    assert "chunks.search_vector @@ " in sql
    assert "ts_rank_cd" in sql
    assert "ORDER BY" in sql
    assert "LIMIT" in sql


def test_build_statement_applies_filters():
    effective_at = datetime(2026, 5, 1, tzinfo=UTC)

    statement = build_lexical_search_statement(
        "frais bancaires",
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
    assert 10 in compiled.params.values()


@pytest.mark.parametrize("query", ["", " ", "\t\n"])
def test_rejects_empty_query(query):
    with pytest.raises(ValueError, match="query"):
        build_lexical_search_statement(query)


def test_rejects_invalid_top_k():
    with pytest.raises(ValueError, match="top_k"):
        build_lexical_search_statement("frais bancaires", top_k=0)


def test_rejects_naive_effective_at():
    with pytest.raises(ValueError, match="timezone-aware"):
        build_lexical_search_statement(
            "frais bancaires",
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
        0.75,
    )

    session = FakeSession([row])

    results = search_lexical_chunks(session, "frais de tenue de compte")

    assert len(results) == 1
    assert results[0].chunk_id == chunk_id
    assert results[0].document_id == document_id
    assert results[0].version_id == version_id
    assert results[0].content == row[1]
    assert results[0].rank_score == pytest.approx(0.75)
    assert session.statement is not None


def test_search_returns_empty_list_when_no_match():
    session = FakeSession([])

    results = search_lexical_chunks(session, "terme inexistant")

    assert results == []
