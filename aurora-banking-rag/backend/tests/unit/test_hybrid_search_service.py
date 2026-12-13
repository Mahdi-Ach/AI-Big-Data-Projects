
import uuid

import pytest

from app.models.chunk import Chunk
from app.retrieval.hybrid_search_service import reciprocal_rank_fusion


def create_chunk() -> Chunk:
    """Create a minimal chunk for RRF tests."""
    return Chunk(
        id=uuid.uuid4(),
        content="Test content",
        chunk_index=0,
        page_number=1,
        token_count=2,
    )


def test_rrf_combines_results_from_multiple_lists() -> None:
    chunk_a = create_chunk()
    chunk_b = create_chunk()
    chunk_c = create_chunk()

    ranked_lists = [
        [(chunk_a, 0.9), (chunk_b, 0.8)],
        [(chunk_b, 0.95), (chunk_c, 0.7)],
    ]

    results = reciprocal_rank_fusion(ranked_lists)

    assert len(results) == 3
    assert results[0][0].id == chunk_b.id
    assert results[1][0].id == chunk_a.id
    assert results[2][0].id == chunk_c.id


def test_rrf_rewards_chunks_present_in_multiple_lists() -> None:
    chunk_a = create_chunk()
    chunk_b = create_chunk()

    ranked_lists = [
        [(chunk_a, 0.9), (chunk_b, 0.8)],
        [(chunk_b, 0.95), (chunk_a, 0.7)],
    ]

    results = reciprocal_rank_fusion(ranked_lists)

    assert results[0][0].id == chunk_a.id
    assert results[1][0].id == chunk_b.id
    assert results[0][1] == pytest.approx(1 / 61 + 1 / 62)
    assert results[1][1] == pytest.approx(1 / 62 + 1 / 61)


def test_rrf_handles_empty_ranked_lists() -> None:
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []


def test_rrf_rejects_invalid_k() -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        reciprocal_rank_fusion([], k=0)
