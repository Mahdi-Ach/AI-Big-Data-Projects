from datetime import UTC, datetime
from uuid import uuid4

from app.core.config import settings
from app.generation.answer_generator import AnswerGenerator
from app.retrieval.hybrid_search import HybridSearchResult
from app.retrieval.reranker import RerankedSearchResult


class DebugClient:
    def __init__(self, client):
        self.client = client

    def chat(self, messages, *, temperature=0.1):
        raw = self.client.chat(messages, temperature=temperature)
        print("JSON brut du modele :", repr(raw))
        return raw


def main() -> None:
    now = datetime.now(UTC)

    result = HybridSearchResult(
        chunk_id=uuid4(),
        content="Le tarif mensuel de tenue de compte est de 5 EUR.",
        chunk_index=0,
        page_number=3,
        document_id=uuid4(),
        bank_name="Banque Exemple",
        title="Tarification des comptes",
        category="tariffs",
        language="fr",
        source_url="https://example.com/tariffs.pdf",
        version_id=uuid4(),
        version_number=1,
        effective_from=now,
        effective_until=None,
        rrf_score=0.03,
        vector_rank=1,
        lexical_rank=1,
        similarity_score=0.9,
        lexical_score=0.1,
    )

    candidate = RerankedSearchResult(
        result=result,
        rerank_score=4.5,
    )

    client = settings.get_ollama_client()
    generator = AnswerGenerator(DebugClient(client))

    print(f"Modele utilise : {client.model}")
    print("Question : Quel est le tarif mensuel ?")
    print("Envoi a Ollama...\n")

    response = generator.generate(
        "Quel est le tarif mensuel de tenue de compte ?",
        [candidate],
    )

    print("Reponse :", response.answer)
    print("Abstention :", response.abstained)

    for citation in response.citations:
        print(
            f"- {citation.source_id} | {citation.title} | "
            f"page {citation.page_number} | version {citation.version_number}"
        )

    if response.abstained:
        raise RuntimeError("Le modele s'est abstenu malgre le passage fourni.")

    if not any(c.source_id == "C1" for c in response.citations):
        raise RuntimeError("La citation attendue C1 est absente.")

    print("\nTest reel Ollama reussi.")


if __name__ == "__main__":
    main()
