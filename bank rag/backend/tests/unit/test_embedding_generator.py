import numpy as np
import pytest

from app.embeddings.embedding_generator import (
    EMBEDDING_DIMENSION,
    EmbeddingGenerator,
)


class FakeModel:
    def __init__(
        self,
        dimension: int = EMBEDDING_DIMENSION,
        invalid_norm: bool = False,
    ) -> None:
        self.dimension = dimension
        self.invalid_norm = invalid_norm
        self.encoded_texts: list[str] = []
        self.received_batch_size: int | None = None

    def get_embedding_dimension(self) -> int:
        return self.dimension

    def encode(
        self,
        sentences: list[str],
        *,
        batch_size: int,
        show_progress_bar: bool,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
    ) -> np.ndarray:
        self.encoded_texts = sentences
        self.received_batch_size = batch_size

        vectors = np.zeros((len(sentences), self.dimension), dtype=np.float32)

        if not self.invalid_norm:
            vectors[:, 0] = 1.0

        return vectors


def test_encode_passages_uses_passage_prefix() -> None:
    model = FakeModel()
    generator = EmbeddingGenerator(model=model)

    embeddings = generator.encode_passages(["Compte Essentiel"])

    assert model.encoded_texts == ["passage: Compte Essentiel"]
    assert len(embeddings) == 1


def test_encode_queries_uses_query_prefix() -> None:
    model = FakeModel()
    generator = EmbeddingGenerator(model=model)

    generator.encode_queries(["Combien coÃ»te le compte ?"])

    assert model.encoded_texts == ["query: Combien coÃ»te le compte ?"]


def test_embeddings_have_384_dimensions() -> None:
    generator = EmbeddingGenerator(model=FakeModel())

    embeddings = generator.encode_passages(["Tarif mensuel"])

    assert len(embeddings[0]) == EMBEDDING_DIMENSION


def test_embeddings_are_normalized() -> None:
    generator = EmbeddingGenerator(model=FakeModel())

    embeddings = generator.encode_passages(["Tarif mensuel"])

    norm = np.linalg.norm(embeddings[0])

    assert norm == pytest.approx(1.0)


def test_multiple_texts_are_encoded_together() -> None:
    model = FakeModel()
    generator = EmbeddingGenerator(model=model, batch_size=16)

    embeddings = generator.encode_passages(["Texte 1", "Texte 2", "Texte 3"])

    assert len(embeddings) == 3
    assert model.received_batch_size == 16


def test_empty_input_returns_empty_list() -> None:
    generator = EmbeddingGenerator(model=FakeModel())

    assert generator.encode_passages([]) == []


def test_whitespace_only_text_is_rejected() -> None:
    generator = EmbeddingGenerator(model=FakeModel())

    with pytest.raises(ValueError, match="empty"):
        generator.encode_passages(["   "])


def test_wrong_model_dimension_is_rejected() -> None:
    with pytest.raises(ValueError, match="Expected 384 dimensions"):
        EmbeddingGenerator(model=FakeModel(dimension=128))


def test_non_normalized_embeddings_are_rejected() -> None:
    generator = EmbeddingGenerator(model=FakeModel(invalid_norm=True))

    with pytest.raises(ValueError, match="not normalized"):
        generator.encode_passages(["Texte de test"])


def test_invalid_batch_size_is_rejected() -> None:
    with pytest.raises(ValueError, match="batch_size"):
        EmbeddingGenerator(model=FakeModel(), batch_size=0)
