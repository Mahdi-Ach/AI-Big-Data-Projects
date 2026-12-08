import math

import pytest

from app.evaluation.metrics import (
    calculate_metrics,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank_at_k,
)


def test_recall_at_k_counts_relevant_retrieved_chunks():
    assert recall_at_k(["a", "x", "b"], ["a", "b"], 2) == 0.5
    assert recall_at_k(["a", "x", "b"], ["a", "b"], 3) == 1.0


def test_precision_at_k_uses_number_of_results_returned():
    assert precision_at_k(["a", "x", "b"], ["a", "b"], 2) == 0.5
    assert precision_at_k(["a"], ["a", "b"], 5) == 1.0


def test_precision_at_k_returns_zero_when_nothing_is_retrieved():
    assert precision_at_k([], ["a"], 5) == 0.0


def test_reciprocal_rank_uses_first_relevant_position():
    assert reciprocal_rank_at_k(["x", "b", "a"], ["a", "b"], 3) == 0.5
    assert reciprocal_rank_at_k(["x", "y"], ["a"], 2) == 0.0


def test_ndcg_is_one_for_perfect_ranking():
    assert ndcg_at_k(["a", "b", "x"], ["a", "b"], 3) == 1.0


def test_ndcg_penalizes_relevant_chunks_ranked_lower():
    actual = ndcg_at_k(["x", "a", "b"], ["a", "b"], 3)
    ideal = 1.0 + 1.0 / math.log2(3)
    expected = (1.0 / math.log2(3) + 1.0 / math.log2(4)) / ideal
    assert actual == pytest.approx(expected)


def test_duplicate_retrieved_ids_are_counted_only_once():
    assert precision_at_k(["a", "a", "x"], ["a"], 3) == 0.5
    assert recall_at_k(["a", "a"], ["a", "b"], 2) == 0.5
    assert reciprocal_rank_at_k(["x", "a", "a"], ["a"], 3) == 0.5


@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_metrics_reject_invalid_k(k):
    with pytest.raises(ValueError, match="positive integer"):
        recall_at_k(["a"], ["a"], k)


def test_recall_and_ndcg_reject_empty_relevance_set():
    with pytest.raises(ValueError, match="must not be empty"):
        recall_at_k(["a"], [], 5)

    with pytest.raises(ValueError, match="must not be empty"):
        ndcg_at_k(["a"], [], 5)


def test_calculate_metrics_returns_expected_metric_names():
    results = calculate_metrics(
        ["a", "x", "b"],
        ["a", "b"],
        ks=(1, 3),
    )

    assert set(results) == {
        "precision@1",
        "recall@1",
        "mrr@1",
        "ndcg@1",
        "precision@3",
        "recall@3",
        "mrr@3",
        "ndcg@3",
    }
    assert results["recall@1"] == 0.5
    assert results["recall@3"] == 1.0
    assert results["mrr@3"] == 1.0
