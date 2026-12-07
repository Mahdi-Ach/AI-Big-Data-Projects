from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.generation.answer_generator import (
    AnswerGenerator,
    GenerationError,
)
from app.generation.ollama_client import OllamaError
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/v1", tags=["Chat"])


@lru_cache(maxsize=1)
def get_embedding_generator() -> EmbeddingGenerator:
    return EmbeddingGenerator()


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoderReranker:
    return CrossEncoderReranker()


@lru_cache(maxsize=1)
def get_answer_generator() -> AnswerGenerator:
    return AnswerGenerator(settings.get_ollama_client())


def get_chat_service(
    db: Annotated[Session, Depends(get_db)],
) -> ChatService:
    return ChatService(
        db=db,
        embedding_generator=get_embedding_generator(),
        reranker=get_reranker(),
        answer_generator=get_answer_generator(),
    )


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask the banking knowledge assistant",
)
def chat(
    request: ChatRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
) -> ChatResponse:
    try:
        return service.ask(request)
    except OllamaError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The language model service is unavailable.",
        ) from exc
    except GenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The language model returned an invalid response.",
        ) from exc
