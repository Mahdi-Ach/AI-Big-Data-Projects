
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.generation.generation_service import generation_service
from app.retrieval.date_resolver import resolve_reference_period
from app.retrieval.neighboring_chunk_service import (
    expand_neighboring_chunks,
)
from app.retrieval.retrieval_service import retrieve_relevant_chunks
from app.retrieval.tariff_retrieval_service import retrieve_relevant_tariffs
from app.schemas.generation import GenerationResult


def answer_question(
    db: Session,
    question: str,
    bank_id: uuid.UUID,
    top_k: int = 5,
    candidate_k: int = 20,
    max_context_chunks: int = 10,
    as_of: date | None = None,
) -> GenerationResult:
    """Retrieve, expand and generate a grounded answer."""

    if max_context_chunks <= 0:
        raise ValueError("max_context_chunks must be positive.")

    reference_period = resolve_reference_period(question)

    period_start = None
    period_end = None

    if reference_period is not None and as_of is None:
        period_start, period_end = reference_period

    ranked_chunks = retrieve_relevant_chunks(
        db=db,
        query=question,
        bank_id=bank_id,
        top_k=top_k,
        candidate_k=candidate_k,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    selected_chunks = expand_neighboring_chunks(
        db=db,
        ranked_chunks=ranked_chunks,
        max_chunks=max_context_chunks,
        window_size=1,
    )
    selected_tariffs = retrieve_relevant_tariffs(
        db=db,
        bank_id=bank_id,
        chunk_ids=[chunk.id for chunk in selected_chunks],
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    return generation_service.generate(
        question=question,
        chunks=selected_chunks,
        tariffs=selected_tariffs,
    )
