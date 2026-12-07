import math
from typing import Any, Protocol, cast

from sentence_transformers import SentenceTransformer

MODEL_NAME = "intfloat/multilingual-e5-small"
EMBEDDING_DIMENSION = 384


class EmbeddingModel(Protocol):
    """Interface minimale du modÃ¨le Sentence Transformers."""

    def get_embedding_dimension(self) -> int | None: ...

    def encode(
        self,
        sentences: list[str],
        *,
        batch_size: int,
        show_progress_bar: bool,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
    ) -> Any: ...


class EmbeddingGenerator:
    """GÃ©nÃ¨re des embeddings normalisÃ©s pour les documents et les questions."""

    def __init__(
        self,
        model: EmbeddingModel | None = None,
        model_name: str = MODEL_NAME,
        batch_size: int = 32,
        device: str | None = None,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero.")

        self.batch_size = batch_size

        if model is None:
            loaded_model = SentenceTransformer(
                model_name,
                device=device,
            )
            self.model = cast(EmbeddingModel, loaded_model)
        else:
            self.model = model

        dimension = self.model.get_embedding_dimension()

        if dimension != EMBEDDING_DIMENSION:
            raise ValueError(f"Expected {EMBEDDING_DIMENSION} dimensions, got {dimension}.")

    def encode_passages(self, texts: list[str]) -> list[list[float]]:
        """Encode les contenus des documents avec le prÃ©fixe passage."""
        return self._encode(texts, prefix="passage: ")

    def encode_queries(self, texts: list[str]) -> list[list[float]]:
        """Encode les questions avec le prÃ©fixe query."""
        return self._encode(texts, prefix="query: ")

    def _encode(
        self,
        texts: list[str],
        prefix: str,
    ) -> list[list[float]]:
        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Texts cannot contain empty or whitespace-only values.")

        prefixed_texts = [f"{prefix}{text}" for text in texts]

        raw_vectors = self.model.encode(
            prefixed_texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        vectors = cast(list[list[float]], raw_vectors.tolist())

        if len(vectors) != len(texts):
            raise ValueError("The model returned an unexpected number of embeddings.")

        normalized_vectors: list[list[float]] = []

        for vector in vectors:
            if len(vector) != EMBEDDING_DIMENSION:
                raise ValueError(f"Expected {EMBEDDING_DIMENSION} dimensions, got {len(vector)}.")

            values = [float(value) for value in vector]

            if not all(math.isfinite(value) for value in values):
                raise ValueError("Embedding contains non-finite values.")

            norm = math.sqrt(sum(value * value for value in values))

            if not math.isclose(norm, 1.0, rel_tol=1e-3, abs_tol=1e-3):
                raise ValueError("Embedding is not normalized.")

            normalized_vectors.append(values)

        return normalized_vectors
