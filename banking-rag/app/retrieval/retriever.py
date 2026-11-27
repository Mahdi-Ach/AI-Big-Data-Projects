
import re
from datetime import date

from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker
from app.generation.context_builder import build_context
from app.retrieval.confidence import assess_retrieval_confidence


class HybridRetriever:

    def __init__(self):
        self.encoder = EmbeddingEncoder()
        self.reranker = Reranker()

    @staticmethod
    def resolve_document_period(
        question: str,
        document_mode: str,
        reference_date: date | None
    ) -> tuple[str, date]:

        if document_mode not in {"all", "current", "historical", "year"}:
            raise ValueError("Mode documentaire invalide.")

        # Une année explicitement mentionnée dans la question
        # est prioritaire sur le mode par défaut "all".
        year_match = re.search(r"\b(20\d{2})\b", question)

        if year_match:
            year = int(year_match.group(1))
            return "year", date(year, 1, 1)

        # Sans année, on utilise la date de référence.
        effective_date = reference_date or date.today()

        if document_mode == "all":
            return "current", effective_date

        if document_mode == "year":
            return "year", effective_date

        return document_mode, effective_date

    def retrieve(
        self,
        question: str,
        top_k: int = 5,
        candidate_k: int = 10,
        document_mode: str = "all",
        reference_date: date | None = None,
        user_id: str | None = None,
        user_role: str = "USER"
    ) -> list[dict]:

        # 1. Déterminer la période documentaire
        effective_mode, effective_date = self.resolve_document_period(
            question=question,
            document_mode=document_mode,
            reference_date=reference_date
        )

        # 2. Encoder la question
        query_embedding = self.encoder.encode_query(question)

        # 3. Recherche vectorielle avec ACL et période
        vector_results = search_similar_chunks(
            query_embedding=query_embedding,
            top_k=candidate_k,
            document_mode=effective_mode,
            reference_date=effective_date,
            user_id=user_id,
            user_role=user_role
        )

        # 4. Recherche lexicale avec ACL et période
        keyword_results = search_keyword_chunks(
            question=question,
            top_k=candidate_k,
            document_mode=effective_mode,
            reference_date=effective_date,
            user_id=user_id,
            user_role=user_role
        )

        # 5. Fusion RRF
        hybrid_results = reciprocal_rank_fusion(
            vector_results=vector_results,
            keyword_results=keyword_results,
            top_k=candidate_k
        )

        # 6. Reranking
        return self.reranker.rerank(
            question=question,
            results=hybrid_results,
            top_k=top_k
        )

    def retrieve_context(
        self,
        question: str,
        top_k: int = 5,
        candidate_k: int = 10,
        document_mode: str = "all",
        reference_date: date | None = None,
        max_context_chars: int = 6000,
        user_id: str | None = None,
        user_role: str = "USER"
    ) -> dict:

        reranked_results = self.retrieve(
            question=question,
            top_k=top_k,
            candidate_k=candidate_k,
            document_mode=document_mode,
            reference_date=reference_date,
            user_id=user_id,
            user_role=user_role
        )

        # 1. Évaluer la pertinence des résultats
        confidence = assess_retrieval_confidence(
            reranked_results=reranked_results,
            minimum_score=-1.0
        )

        # 2. Afficher les informations de diagnostic
        print("\n========== RETRIEVAL CONFIDENCE ==========")
        print(confidence)

        for index, result in enumerate(reranked_results, start=1):
            print(f"\n--- RESULTAT {index} ---")
            print("Source :", result["chunk"].get("metadata", {}).get("source"))
            print("CrossEncoder :", result.get("cross_encoder_score"))
            print("Score final :", result.get("rerank_score"))
            print("Type :", result["chunk"].get("metadata", {}).get("chunk_type"))
            print("Contenu :", result["chunk"].get("content", "")[:1200])

        # 3. Construire le contexte
        context_data = build_context(
            reranked_results=reranked_results,
            max_context_chars=max_context_chars
        )

        # 4. Ajouter le score de confiance
        context_data["retrieval_confidence"] = confidence

        return context_data