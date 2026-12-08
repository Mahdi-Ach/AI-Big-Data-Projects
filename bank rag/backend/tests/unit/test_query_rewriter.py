import pytest

from app.retrieval.query_rewriter import build_lexical_query


def test_build_lexical_query_removes_french_stop_words() -> None:
    question = (
        "Quel est le tarif mensuel de tenue de compte actif "
        "en euros pour un client résidant en France ?"
    )

    result = build_lexical_query(question)

    assert result == (
        "tarif OR mensuel OR tenue OR compte OR actif OR euros OR client OR résidant OR france"
    )


def test_build_lexical_query_removes_duplicate_terms() -> None:
    assert build_lexical_query("Frais de compte et frais bancaires") == (
        "frais OR compte OR bancaires"
    )


def test_build_lexical_query_preserves_meaningful_accents() -> None:
    assert build_lexical_query("Quels sont les frais élevés ?") == ("frais OR élevés")


def test_build_lexical_query_falls_back_when_only_stop_words_remain() -> None:
    question = "Quel est le de la ?"

    assert build_lexical_query(question) == question


@pytest.mark.parametrize("question", ["", " ", "\t\n"])
def test_build_lexical_query_rejects_empty_question(question: str) -> None:
    with pytest.raises(ValueError, match="question"):
        build_lexical_query(question)
