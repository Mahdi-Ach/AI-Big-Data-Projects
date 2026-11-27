from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker
from app.generation.context_builder import build_context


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

    reranker = Reranker()

    reranked_results = reranker.rerank(
        question=question,
        results=hybrid_results,
        top_k=5
    )

    context_data = build_context(reranked_results)

    print("\n===== GENERATED CONTEXT =====")
    print(context_data["context"])

    print("\n===== SOURCES =====")

    for source in context_data["sources"]:
        print(source)

    print("\n===== CONTEXT STATISTICS =====")
    print(f"Context size : {context_data['context_size']} characters")
    print(f"Sources count : {len(context_data['sources'])}")


if __name__ == "__main__":
    main()