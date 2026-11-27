
from datetime import date

from app.retrieval.retriever import HybridRetriever


def main():
    retriever = HybridRetriever()

    question = "Combien coûte le Compte Essentiel par mois ?"

    results = retriever.retrieve(
        question=question,
        top_k=5,
        candidate_k=10,
        document_mode="historical",
        reference_date=date(2026, 11, 26)
    )

    print("===== HYBRID RETRIEVER =====")
    print("Question :", question)
    print("Nombre de résultats :", len(results))

    for rank, result in enumerate(results, start=1):
        chunk = result["chunk"]

        print(f"\n--- Résultat {rank} ---")
        print("RRF score :", round(result["rrf_score"], 5))
        print("Cross-Encoder :", round(result["cross_encoder_score"], 4))
        print("Bonus lexical :", result["lexical_bonus"])
        print("Bonus exact :", result["exact_bonus"])
        print("Score final :", round(result["rerank_score"], 4))
        print("Vector rank :", result["vector_rank"])
        print("Keyword rank :", result["keyword_rank"])
        print("Page :", chunk["page"])
        print("Contenu :")
        print(chunk["content"][:400])


if __name__ == "__main__":
    main()
