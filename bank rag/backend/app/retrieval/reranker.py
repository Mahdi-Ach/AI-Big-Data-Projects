import math
from dataclasses import dataclass
from typing import Any, Protocol

from app.retrieval.hybrid_search import HybridSearchResult

RERANKER_MODEL_NAME = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


class CrossEncoderProtocol(Protocol):
    def predict(
        self,
        sentences: list[tuple[str, str]],
        **kwargs: Any,
    ) -> Any: ...


@dataclass(frozen=True)
class RerankedSearchResult:
    result: HybridSearchResult
    rerank_score: float


class CrossEncoderReranker:
    def __init__(
        self,
        model_name: str = RERANKER_MODEL_NAME,
        *,
        batch_size: int = 16,
        max_length: int = 512,
        model: CrossEncoderProtocol | None = None,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero.")

        if max_length <= 0:
            raise ValueError("max_length must be greater than zero.")

        self.model_name = model_name
        self.batch_size = batch_size
        self.max_length = max_length
        self._model = model

    def _get_model(self) -> CrossEncoderProtocol:
        if self._model is None:
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(
                self.model_name,
                max_length=self.max_length,
            )

        return self._model

    def rerank_chunks(
        self,
        query: str,
        candidates: list[HybridSearchResult],
        *,
        top_k: int = 5,
    ) -> list[RerankedSearchResult]:
        if not query.strip():
            raise ValueError("query must not be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if not candidates:
            return []

        pairs = [(query, candidate.content) for candidate in candidates]

        raw_scores = self._get_model().predict(
            pairs,
            batch_size=self.batch_size,
            show_progress_bar=False,
        )

        scores = [float(score) for score in raw_scores]

        if len(scores) != len(candidates):
            raise ValueError("The model returned an unexpected number of scores.")

        if not all(math.isfinite(score) for score in scores):
            raise ValueError("The model returned a non-finite score.")

        ranked_results = [
            RerankedSearchResult(result=candidate, rerank_score=score)
            for candidate, score in zip(candidates, scores, strict=True)
        ]

        ranked_results.sort(
            key=lambda item: (
                -item.rerank_score,
                -item.result.rrf_score,
                item.result.chunk_id.hex,
            )
        )

        return ranked_results[:top_k]
