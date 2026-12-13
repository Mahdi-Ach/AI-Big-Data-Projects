
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.generation.generation_service import generation_service
from app.retrieval.retrieval_service import retrieve_relevant_chunks
from app.schemas.generation import GenerationResult


def answer_question(
    db: Session,
    question: str,
    bank_id: uuid.UUID,
    top_k: int = 5,
    candidate_k: int = 20,
    max_context_chunks: int = 3,
    as_of: date | None = None,
) -> GenerationResult:
    """Retrieve relevant chunks and generate a grounded answer."""

    if max_context_chunks <= 0:
        raise ValueError("max_context_chunks must be positive.")

    ranked_chunks = retrieve_relevant_chunks(
        db=db,
        query=question,
        bank_id=bank_id,
        top_k=top_k,
        candidate_k=candidate_k,
        as_of=as_of,
    )

    selected_chunks = [
        chunk
        for chunk, _ in ranked_chunks[:max_context_chunks]
    ]

    return generation_service.generate(
        question=question,
        chunks=selected_chunks,
    )
