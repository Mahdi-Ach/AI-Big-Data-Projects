
from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks


def main():
    encoder = EmbeddingEncoder()

    question = "Combien coûte le Compte Essentiel par mois ?"
    query_embedding = encoder.encode_query(question)

    results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=5,
        document_mode="all"
    )

    print("===== VECTOR SEARCH =====")
    print("Question :", question)
    print("Nombre de résultats :", len(results))

    for rank, result in enumerate(results, start=1):
        print(f"\n--- Résultat {rank} ---")
        print("Score :", round(result["score"], 4))
        print("Document ID :", result["document_id"])
        print("Page :", result["page"])
        print("Section :", result["section"])
        print("Contenu :")
        print(result["content"][:500])


if __name__ == "__main__":
    main()
