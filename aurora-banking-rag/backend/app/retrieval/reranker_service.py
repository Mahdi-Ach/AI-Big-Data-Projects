
from functools import cached_property
from typing import cast

from sentence_transformers import CrossEncoder

from app.models.chunk import Chunk


class RerankerService:
    """Rerank retrieved chunks using a Cross-Encoder model."""

    def __init__(
        self,
        model_name: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    ) -> None:
        self.model_name = model_name

    @cached_property
    def model(self) -> CrossEncoder:
        """Load the Cross-Encoder model only once."""
        return cast(CrossEncoder, CrossEncoder(self.model_name))

    def rerank(
        self,
        query: str,
        chunks: list[Chunk],
        top_k: int = 5,
    ) -> list[tuple[Chunk, float]]:
        """Rank chunks by their relevance to the query."""

        if not query.strip() or not chunks or top_k <= 0:
            return []

        pairs = [
            (query, chunk.content)
            for chunk in chunks
        ]

        scores = self.model.predict(
            pairs,
            show_progress_bar=False,
        )

        ranked_results = [
            (chunk, float(score))
            for chunk, score in zip(chunks, scores, strict=True)
        ]

        return sorted(
            ranked_results,
            key=lambda item: item[1],
            reverse=True,
        )[:top_k]


reranker_service = RerankerService()
