import math
from datetime import UTC, datetime
from uuid import uuid4

from app.retrieval.hybrid_search import HybridSearchResult
from app.retrieval.reranker import CrossEncoderReranker


def make_candidate(content: str, index: int) -> HybridSearchResult:
    return HybridSearchResult(
        chunk_id=uuid4(),
        content=content,
        chunk_index=index,
        page_number=index + 1,
        document_id=uuid4(),
        bank_name="Demo Bank",
        title="Document bancaire de démonstration",
        category="fees",
        language="fr",
        source_url=None,
        version_id=uuid4(),
        version_number=1,
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_until=None,
        rrf_score=0.02,
        vector_rank=index + 1,
        lexical_rank=index + 1,
        similarity_score=0.8,
        lexical_score=0.1,
    )


def main() -> None:
    query = "Quels sont les frais de tenue de compte ?"

    candidates = [
        make_candidate(
            "Les frais de tenue de compte sont de 5 euros par mois.",
            0,
        ),
        make_candidate(
            "La banque propose plusieurs cartes bancaires avec des plafonds différents.",
            1,
        ),
        make_candidate(
            "Les frais de tenue de compte sont prélevés mensuellement sur le compte courant.",
            2,
        ),
        make_candidate(
            "Pour demander un crédit immobilier, le client doit fournir des justificatifs.",
            3,
        ),
    ]

    reranker = CrossEncoderReranker()
    results = reranker.rerank_chunks(query, candidates, top_k=4)

    assert len(results) == 4
    assert all(math.isfinite(item.rerank_score) for item in results)

    print("\nREAL CROSS-ENCODER VALIDATED")
    print(f"Model: {reranker.model_name}")
    print(f"Query: {query}\n")

    for rank, item in enumerate(results, start=1):
        print(f"Rank {rank} | Score: {item.rerank_score:.6f}")
        print(item.result.content)
        print()

    print("The real Cross-Encoder successfully ranked the candidates.")


if __name__ == "__main__":
    main()
