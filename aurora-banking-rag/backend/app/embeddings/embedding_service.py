
from functools import cached_property
from typing import cast

from sentence_transformers import SentenceTransformer

from app.core.config import settings


class EmbeddingService:
    """Generate embeddings for user queries and document passages."""

    def __init__(self) -> None:
        self.model_name = settings.embedding_model
        self.dimension = settings.embedding_dimension

    @cached_property
    def model(self) -> SentenceTransformer:
        """Load the embedding model only once per service instance."""
        return SentenceTransformer(self.model_name)

    def encode_query(self, text: str) -> list[float]:
        """Encode a user query into a normalized vector."""
        if not text.strip():
            raise ValueError("Query text cannot be empty.")

        embedding = self.model.encode(
            f"query: {text}",
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

        return cast(list[float], embedding.tolist())

    def encode_passages(self, texts: list[str]) -> list[list[float]]:
        """Encode multiple document passages into normalized vectors."""
        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Passage texts cannot contain empty strings.")

        prefixed_texts = [f"passage: {text}" for text in texts]

        embeddings = self.model.encode(
            prefixed_texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        return cast(list[list[float]], embeddings.tolist())


embedding_service = EmbeddingService()
