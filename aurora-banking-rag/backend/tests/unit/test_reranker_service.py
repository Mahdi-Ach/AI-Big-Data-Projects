
import uuid
from unittest.mock import Mock

from app.models.chunk import Chunk
from app.retrieval.reranker_service import RerankerService


def create_chunk(content: str) -> Chunk:
    """Create a minimal chunk for reranker tests."""
    return Chunk(
        id=uuid.uuid4(),
        content=content,
        chunk_index=0,
        page_number=1,
        token_count=5,
    )


def test_rerank_sorts_chunks_by_descending_score() -> None:
    service = RerankerService()
    mock_model = Mock()
    service.__dict__["model"] = mock_model

    chunk_a = create_chunk("Les frais de compte sont gratuits.")
    chunk_b = create_chunk("La carte bancaire coûte 42 euros.")
    chunk_c = create_chunk("Les virements sont gratuits.")

    mock_model.predict.return_value = [0.2, 0.9, 0.5]

    results = service.rerank(
        query="Quel est le prix de la carte bancaire ?",
        chunks=[chunk_a, chunk_b, chunk_c],
    )

    assert [chunk.id for chunk, _ in results] == [
        chunk_b.id,
        chunk_c.id,
        chunk_a.id,
    ]
    assert [score for _, score in results] == [0.9, 0.5, 0.2]


def test_rerank_respects_top_k() -> None:
    service = RerankerService()
    mock_model = Mock()
    service.__dict__["model"] = mock_model
    mock_model.predict.return_value = [0.2, 0.9, 0.5]

    chunks = [
        create_chunk("Passage A"),
        create_chunk("Passage B"),
        create_chunk("Passage C"),
    ]

    results = service.rerank(
        query="Question de test",
        chunks=chunks,
        top_k=2,
    )

    assert len(results) == 2
    assert results[0][1] == 0.9


def test_rerank_returns_empty_for_empty_query() -> None:
    service = RerankerService()

    results = service.rerank(
        query="   ",
        chunks=[create_chunk("Passage de test")],
    )

    assert results == []


def test_rerank_returns_empty_for_empty_chunks() -> None:
    service = RerankerService()

    results = service.rerank(
        query="Question de test",
        chunks=[],
    )

    assert results == []


def test_rerank_returns_empty_for_invalid_top_k() -> None:
    service = RerankerService()

    results = service.rerank(
        query="Question de test",
        chunks=[create_chunk("Passage de test")],
        top_k=0,
    )

    assert results == []

def test_rerank_uses_chunk_content_only() -> None:
    service = RerankerService()
    mock_model = Mock()
    service.__dict__["model"] = mock_model
    mock_model.predict.return_value = [0.9]

    chunk = Mock(spec=Chunk)
    chunk.content = "La tenue de compte coûte 2,00 EUR."

    document = Mock()
    document.title = "Tarifs particuliers 2026"
    document.category = "tarifs"

    document_version = Mock()
    document_version.document = document
    chunk.document_version = document_version

    service.rerank(
        query="Combien coûte la tenue de compte ?",
        chunks=[chunk],
    )

    pairs = mock_model.predict.call_args.args[0]

    assert pairs == [
        (
            "Combien coûte la tenue de compte ?",
            (
                "Document: Tarifs particuliers 2026\n"
                "Category: tarifs\n"
                "Content: La tenue de compte coûte 2,00 EUR."
            ),
        )
    ]
