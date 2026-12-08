from app.retrieval import hybrid_search


def test_hybrid_search_uses_separate_lexical_query(
    monkeypatch,
) -> None:
    captured = {}

    def fake_vector_search(session, query_embedding, **kwargs):
        captured["vector_embedding"] = query_embedding
        return []

    def fake_lexical_search(session, query, **kwargs):
        captured["lexical_query"] = query
        return []

    monkeypatch.setattr(
        hybrid_search,
        "search_similar_chunks",
        fake_vector_search,
    )
    monkeypatch.setattr(
        hybrid_search,
        "search_lexical_chunks",
        fake_lexical_search,
    )

    hybrid_search.search_hybrid_chunks(
        session=None,
        query="Question originale compl?te",
        query_embedding=[0.1] * 384,
        lexical_query="tenue OR compte",
    )

    assert captured["vector_embedding"] == [0.1] * 384
    assert captured["lexical_query"] == "tenue OR compte"


def test_hybrid_search_defaults_to_original_query_for_lexical_search(
    monkeypatch,
) -> None:
    captured = {}

    def fake_vector_search(session, query_embedding, **kwargs):
        return []

    def fake_lexical_search(session, query, **kwargs):
        captured["lexical_query"] = query
        return []

    monkeypatch.setattr(
        hybrid_search,
        "search_similar_chunks",
        fake_vector_search,
    )
    monkeypatch.setattr(
        hybrid_search,
        "search_lexical_chunks",
        fake_lexical_search,
    )

    hybrid_search.search_hybrid_chunks(
        session=None,
        query="Question originale",
        query_embedding=[0.1] * 384,
    )

    assert captured["lexical_query"] == "Question originale"
