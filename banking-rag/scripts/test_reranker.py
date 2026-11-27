from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker


def main():

    question = "Combien coûte le Compte Essentiel par mois ?"

    # 1. Vector Search
    encoder = EmbeddingEncoder()
    query_embedding = encoder.encode_query(question)

    vector_results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=5
    )

    # 2. Keyword Search
    keyword_results = search_keyword_chunks(
        question=question,
        top_k=5
    )

    # 3. Hybrid Search
    hybrid_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        top_k=5
    )

    # 4. Reranking
    reranker = Reranker()

    reranked_results = reranker.rerank(
        question=question,
        results=hybrid_results,
        top_k=5
    )

    print("\n===== RESULTS AFTER RERANKING =====")

    for rank, result in enumerate(reranked_results, start=1):

        chunk = result["chunk"]

        print(f"\n--- Result {rank} ---")
        print(f"Rerank Score : {result['rerank_score']:.4f}")
        print(f"RRF Score : {result['rrf_score']:.4f}")
        print(f"Page : {chunk['page']}")
        print(f"Section : {chunk['section']}")
        print(f"Content :\n{chunk['content']}")


if __name__ == "__main__":
    main()