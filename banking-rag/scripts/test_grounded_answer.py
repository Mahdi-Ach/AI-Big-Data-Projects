from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker
from app.generation.context_builder import build_context
from app.generation.answer import generate_grounded_answer
from app.retrieval.confidence import assess_retrieval_confidence

def main():

    question = "Combien coûte le Compte Essentiel par mois ?"

    print("===== 1. VECTOR SEARCH =====")

    encoder = EmbeddingEncoder()
    query_embedding = encoder.encode_query(question)

    vector_results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=5
    )

    print(f"Résultats vectoriels : {len(vector_results)}")

    print("\n===== 2. KEYWORD SEARCH =====")

    keyword_results = search_keyword_chunks(
        question=question,
        top_k=5
    )

    print(f"Résultats lexicaux : {len(keyword_results)}")

    print("\n===== 3. HYBRID SEARCH =====")

    hybrid_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        top_k=5
    )

    print(f"Résultats hybrides : {len(hybrid_results)}")

    print("\n===== 4. RERANKING =====")

    reranker = Reranker()

    reranked_results = reranker.rerank(
        question=question,
        results=hybrid_results,
        top_k=5
    )
    # Vérification de la pertinence des résultats
    confidence = assess_retrieval_confidence(reranked_results)

    print("\n===== RETRIEVAL CONFIDENCE =====")
    print("Peut répondre :", confidence["can_answer"])
    print("Raison :", confidence["reason"])
    print("Meilleur score :", confidence["best_score"])

    # Arrêt si aucun résultat suffisamment pertinent
    if not confidence["can_answer"]:
        print("\n===== RÉPONSE =====")
        print("Je ne dispose pas d'informations suffisantes pour répondre.")
        exit()
    print(f"Résultats rerankés : {len(reranked_results)}")

    print("\n===== 5. CONTEXT BUILDING =====")

    context_data = build_context(reranked_results)

    print(f"Sources : {len(context_data['sources'])}")
    print(f"Context size : {context_data['context_size']}")

    print("\n===== CONTEXT DEBUG =====")
    print(context_data["context"][:2000])

    print("\n===== SOURCE IDS =====")
    for source in context_data["sources"]:
        print(
            source["source_id"],
            source["source"],
            source["page"]
        )

    print("\n===== 6. GROUNDED ANSWER =====")

    result = generate_grounded_answer(
        question=question,
        context_data=context_data
    )

    print("\nRéponse du LLM :")
    print(result["answer"])

    print("\nSources associées :")

    for source in result["sources"]:
        print(
            f"- {source['source']} | "
            f"Page {source['page']} | "
            f"Version {source['document_version']} | "
            f"Statut {source['document_status']}"
        )
    print("\nCitation manquante :", result["citation_missing"])
    print("Citations invalides :", result["invalid_citations"])

if __name__ == "__main__":
    main()