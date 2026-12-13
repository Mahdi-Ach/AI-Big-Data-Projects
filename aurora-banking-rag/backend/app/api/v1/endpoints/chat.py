
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_service import answer_question

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Annotated[Session, Depends(get_db)],
) -> ChatResponse:
    """Answer a banking question using the RAG pipeline."""

    result = answer_question(
        db=db,
        question=payload.question,
        bank_id=payload.bank_id,
    )

    return ChatResponse(
        answer=result.answer,
        model=result.model,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
        sources=result.sources,
    )
