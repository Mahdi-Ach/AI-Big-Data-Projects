
import uuid
from unittest.mock import MagicMock

from app.repositories.lexical_search_repository import search_chunks_lexically


def test_empty_query_returns_empty_list() -> None:
    db = MagicMock()
    bank_id = uuid.uuid4()

    results = search_chunks_lexically(
        db=db,
        query="   ",
        bank_id=bank_id,
    )

    assert results == []
    db.execute.assert_not_called()


def test_invalid_top_k_returns_empty_list() -> None:
    db = MagicMock()
    bank_id = uuid.uuid4()

    results = search_chunks_lexically(
        db=db,
        query="frais de compte",
        bank_id=bank_id,
        top_k=0,
    )

    assert results == []
    db.execute.assert_not_called()


def test_search_builds_query_with_bank_and_document_filters() -> None:
    db = MagicMock()
    db.execute.return_value.all.return_value = []

    bank_id = uuid.uuid4()

    results = search_chunks_lexically(
        db=db,
        query="frais de compte",
        bank_id=bank_id,
        top_k=5,
    )

    assert results == []
    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]
    sql = str(statement.compile(compile_kwargs={"literal_binds": False}))

    assert "chunks" in sql
    assert "document_versions" in sql
    assert "documents" in sql
    assert "search_vector" in sql
    assert "bank_id" in sql
    assert "document_versions.status" in sql
    assert "effective_from" in sql
    assert "effective_until" in sql
    assert "LIMIT" in sql
