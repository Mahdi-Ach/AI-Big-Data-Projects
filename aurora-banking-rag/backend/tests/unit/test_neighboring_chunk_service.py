
import uuid
from unittest.mock import Mock

from app.models.chunk import Chunk
from app.retrieval.neighboring_chunk_service import (
    expand_neighboring_chunks,
)


def create_chunk(
    document_version_id: uuid.UUID,
    chunk_index: int,
    content: str,
) -> Chunk:
    return Chunk(
        id=uuid.uuid4(),
        document_version_id=document_version_id,
        chunk_index=chunk_index,
        content=content,
        page_number=1,
        token_count=5,
    )


def test_expansion_includes_previous_and_next_chunks() -> None:
    version_id = uuid.uuid4()

    center = create_chunk(version_id, 5, "Passage central")
    previous = create_chunk(version_id, 4, "Passage précédent")
    following = create_chunk(version_id, 6, "Passage suivant")

    db = Mock()
    db.scalars.return_value.all.return_value = [
        previous,
        center,
        following,
    ]

    results = expand_neighboring_chunks(
        db=db,
        ranked_chunks=[(center, 0.9)],
        window_size=1,
    )

    assert [chunk.chunk_index for chunk in results] == [4, 5, 6]


def test_expansion_removes_duplicate_chunks() -> None:
    version_id = uuid.uuid4()

    chunk_a = create_chunk(version_id, 5, "Passage A")
    chunk_b = create_chunk(version_id, 6, "Passage B")

    db = Mock()
    db.scalars.return_value.all.side_effect = [
        [chunk_a, chunk_b],
        [chunk_a, chunk_b],
    ]

    results = expand_neighboring_chunks(
        db=db,
        ranked_chunks=[
            (chunk_a, 0.9),
            (chunk_b, 0.8),
        ],
    )

    assert len(results) == 2
    assert [chunk.chunk_index for chunk in results] == [5, 6]


def test_expansion_respects_max_chunks() -> None:
    version_id = uuid.uuid4()

    center = create_chunk(version_id, 5, "Passage central")
    previous = create_chunk(version_id, 4, "Passage précédent")
    following = create_chunk(version_id, 6, "Passage suivant")

    db = Mock()
    db.scalars.return_value.all.return_value = [
        previous,
        center,
        following,
    ]

    results = expand_neighboring_chunks(
        db=db,
        ranked_chunks=[(center, 0.9)],
        max_chunks=2,
    )

    assert len(results) == 2


def test_expansion_returns_empty_for_invalid_inputs() -> None:
    db = Mock()

    assert expand_neighboring_chunks(db, []) == []
    assert expand_neighboring_chunks(
        db,
        [(create_chunk(uuid.uuid4(), 0, "Test"), 0.9)],
        max_chunks=0,
    ) == []

    db.scalars.assert_not_called()


def test_expansion_preserves_ranked_document_priority() -> None:
    version_2026 = uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")
    version_2025 = uuid.UUID("00000000-0000-0000-0000-000000000001")

    chunk_2026 = create_chunk(
        version_2026,
        5,
        "Tarif Premium 2026",
    )
    chunk_2025 = create_chunk(
        version_2025,
        5,
        "Tarif Premium 2025",
    )

    db = Mock()
    db.scalars.return_value.all.side_effect = [
        [chunk_2026],
        [chunk_2025],
    ]

    results = expand_neighboring_chunks(
        db=db,
        ranked_chunks=[
            (chunk_2026, 0.9),
            (chunk_2025, 0.8),
        ],
        max_chunks=2,
        window_size=0,
    )

    assert results == [chunk_2026, chunk_2025]
