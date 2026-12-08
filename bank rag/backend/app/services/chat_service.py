from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.embeddings.embedding_generator import EmbeddingGenerator
from app.generation.answer_generator import AnswerGenerator
from app.retrieval.query_rewriter import build_lexical_query
from app.retrieval.reranked_search import search_reranked_chunks
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas.chat import ChatRequest, ChatResponse


class ChatService:
    def __init__(
        self,
        db: Session,
        embedding_generator: EmbeddingGenerator,
        reranker: CrossEncoderReranker,
        answer_generator: AnswerGenerator,
    ) -> None:
        self.db = db
        self.embedding_generator = embedding_generator
        self.reranker = reranker
        self.answer_generator = answer_generator

    def ask(self, request: ChatRequest) -> ChatResponse:
        query_embedding = self.embedding_generator.encode_queries([request.question])[0]

        effective_at = request.effective_at or datetime.now(UTC)

        candidates = search_reranked_chunks(
            self.db,
            request.question,
            query_embedding,
            reranker=self.reranker,
            lexical_query=build_lexical_query(request.question),
            top_k=request.top_k,
            candidate_k=request.candidate_k,
            bank_name=request.bank_name,
            category=request.category,
            language=request.language,
            effective_at=effective_at,
        )

        result = self.answer_generator.generate(
            request.question,
            candidates,
        )

        return ChatResponse(
            answer=result.answer,
            abstained=result.abstained,
            citations=result.citations,
            retrieval_count=len(candidates),
        )
