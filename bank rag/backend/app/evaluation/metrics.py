"""Deterministic information-retrieval evaluation metrics."""

from collections.abc import Sequence
from math import log2


def _validate_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError("k must be a positive integer")


def _unique(values: Sequence[str]) -> list[str]:
    """Remove duplicates while preserving ranking order."""
    return list(dict.fromkeys(values))


def recall_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Return the fraction of relevant documents retrieved in the top k."""
    _validate_k(k)
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("relevant_ids must not be empty")

    retrieved = set(_unique(retrieved_ids[:k]))
    return len(retrieved & relevant) / len(relevant)


def precision_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Return relevant results divided by the number of unique results returned."""
    _validate_k(k)
    retrieved = _unique(retrieved_ids[:k])
    if not retrieved:
        return 0.0

    relevant = set(relevant_ids)
    return sum(item in relevant for item in retrieved) / len(retrieved)


def reciprocal_rank_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Return the reciprocal rank of the first relevant result, up to k."""
    _validate_k(k)
    relevant = set(relevant_ids)

    for rank, item in enumerate(_unique(retrieved_ids[:k]), start=1):
        if item in relevant:
            return 1.0 / rank

    return 0.0


def ndcg_at_k(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    k: int,
) -> float:
    """Return binary-relevance normalized discounted cumulative gain."""
    _validate_k(k)
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("relevant_ids must not be empty")

    retrieved = _unique(retrieved_ids[:k])
    dcg = sum(
        1.0 / log2(rank + 1) for rank, item in enumerate(retrieved, start=1) if item in relevant
    )

    ideal_relevant_count = min(len(relevant), k)
    ideal_dcg = sum(1.0 / log2(rank + 1) for rank in range(1, ideal_relevant_count + 1))

    return dcg / ideal_dcg if ideal_dcg else 0.0


def calculate_metrics(
    retrieved_ids: Sequence[str],
    relevant_ids: Sequence[str],
    ks: Sequence[int] = (1, 3, 5, 10),
) -> dict[str, float]:
    """Calculate retrieval metrics at each requested cutoff."""
    if not relevant_ids:
        raise ValueError("relevant_ids must not be empty")
    if not ks:
        raise ValueError("ks must not be empty")

    results: dict[str, float] = {}
    for k in ks:
        _validate_k(k)
        results[f"precision@{k}"] = precision_at_k(retrieved_ids, relevant_ids, k)
        results[f"recall@{k}"] = recall_at_k(retrieved_ids, relevant_ids, k)
        results[f"mrr@{k}"] = reciprocal_rank_at_k(retrieved_ids, relevant_ids, k)
        results[f"ndcg@{k}"] = ndcg_at_k(retrieved_ids, relevant_ids, k)

    return results
