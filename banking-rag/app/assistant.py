from datetime import date

from app.retrieval.retriever import HybridRetriever
from app.generation.answer import generate_grounded_answer
from app.generation.structured_answer import build_structured_answer


class BankingAssistant:

    def __init__(self):
        self.retriever = HybridRetriever()

    def ask(
        self,
        question: str,
        top_k: int = 5,
        candidate_k: int = 10,
        document_mode: str = "all",
        reference_date: date | None = None,
        user_id: str | None = None,
        user_role: str = "USER"
    ) -> dict:

        # 1. Recherche documentaire avec les permissions utilisateur
        context_data = self.retriever.retrieve_context(
            question=question,
            top_k=top_k,
            candidate_k=candidate_k,
            document_mode=document_mode,
            reference_date=reference_date,
            user_id=user_id,
            user_role=user_role
        )

        # 2. Essayer d'abord une réponse structurée déterministe
        structured_result = build_structured_answer(
            question=question,
            context_data=context_data
        )

        if structured_result is not None:
            return {
                **structured_result,
                "context_size": context_data["context_size"],
                "retrieved_sources": context_data["sources"]
            }

        # 3. Pour les autres réponses, conserver le contrôle de confiance
        confidence = context_data["retrieval_confidence"]

        if not confidence["can_answer"]:
            return {
                "answer": (
                    "Je ne trouve pas d'informations suffisamment pertinentes "
                    "dans les documents disponibles pour répondre à votre question. "
                    "Essayez de reformuler votre demande."
                ),
                "sources": [],
                "warnings": [],
                "citation_missing": False,
                "invalid_citations": [],
                "generation_method": "retrieval_abstention",
                "context_size": context_data["context_size"],
                "retrieved_sources": context_data["sources"]
            }

        # 4. Génération LLM avec les sources sélectionnées
        result = generate_grounded_answer(
            question=question,
            context_data=context_data
        )

        return {
            **result,
            "context_size": context_data["context_size"],
            "retrieved_sources": context_data["sources"]
        }