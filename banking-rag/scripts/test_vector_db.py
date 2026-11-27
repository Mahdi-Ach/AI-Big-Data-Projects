
from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks


def main():

    question = "Combien coûte le Compte Essentiel par mois ?"

    print("===== VECTOR DATABASE SEARCH =====")
    print("Question :", question)

    # 1. Transformer la question en embedding
    encoder = EmbeddingEncoder()
    query_embedding = encoder.encode_query(question)

    # 2. Rechercher les chunks dans PostgreSQL
    results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=5
    )

    # 3. Afficher les résultats
    print("\n===== TOP 5 RESULTS =====")

    for index, result in enumerate(results, start=1):

        print(f"\n--- Result {index} ---")
        print("Chunk ID :", result["chunk_id"])
        print("Score :", round(result["score"], 4))
        print("Page :", result["page"])
        print("Section :", result["section"])
        print("Content :")
        print(result["content"])


if __name__ == "__main__":
    main()
