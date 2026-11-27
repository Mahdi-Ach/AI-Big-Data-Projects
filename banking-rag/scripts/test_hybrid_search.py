from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion


def main():
    question = "Combien coûte le Compte Essentiel par mois ?"

    encoder = EmbeddingEncoder()
    query_embedding = encoder.encode_query(question)

    vector_results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=5
    )

    keyword_results = search_keyword_chunks(
        question=question,
        top_k=5
    )

    hybrid_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        top_k=5
    )

    print("===== HYBRID SEARCH =====")
    print(f"Question : {question}")

    for rank, result in enumerate(hybrid_results, start=1):
        chunk = result["chunk"]

        print(f"\n--- Result {rank} ---")
        print(f"RRF Score : {result['rrf_score']:.4f}")
        print(f"Vector Rank : {result['vector_rank']}")
        print(f"Keyword Rank : {result['keyword_rank']}")
        print(f"Page : {chunk['page']}")
        print(f"Section : {chunk['section']}")
        print(f"Content :\n{chunk['content']}")


if __name__ == "__main__":
    main()