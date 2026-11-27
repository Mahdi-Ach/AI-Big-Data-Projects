
from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker

from app.evaluation.dataset import load_evaluation_dataset
from app.evaluation.metrics import (
    is_relevant,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank
)


def main():

    dataset = load_evaluation_dataset(
        "data/evaluation/questions.json"
    )

    encoder = EmbeddingEncoder()
    reranker = Reranker()

    recall_scores = []
    mrr_scores = []

    print("===== RAG RETRIEVAL EVALUATION =====")

    for item in dataset:

        question_id = item["id"]
        question = item["question"]
        relevant_sources = item["relevant_sources"]

        print(f"\n===== QUESTION {question_id} =====")
        print(question)

        # 1. Embedding
        query_embedding = encoder.encode_query(question)

        # 2. Recherche vectorielle
        vector_results = search_similar_chunks(
            query_embedding=query_embedding,
            top_k=5
        )

        display_results("VECTOR SEARCH", vector_results, "vector")


        # 3. Recherche lexicale
        keyword_results = search_keyword_chunks(
            question=question,
            top_k=5
        )

        display_results("KEYWORD SEARCH", keyword_results, "keyword")


        # 4. Fusion hybride
        hybrid_results = reciprocal_rank_fusion(
            vector_results=vector_results,
            keyword_results=keyword_results,
            top_k=5
        )

        display_results("HYBRID SEARCH - RRF", hybrid_results, "rrf")


        # 5. Reranking
        reranked_results = reranker.rerank(
            question=question,
            results=hybrid_results,
            top_k=5
        )
        # Diagnostic de confiance
        if reranked_results:
            best_result = reranked_results[0]

            best_score = best_result["rerank_score"]

            second_score = (
                reranked_results[1]["rerank_score"]
                if len(reranked_results) > 1
                else None
            )

            score_gap = (
                best_score - second_score
                if second_score is not None
                else None
            )

            print("\n===== RETRIEVAL CONFIDENCE =====")
            print("Question :", question)
            print("Meilleur score :", round(best_score, 4))
            print("Deuxième score :", second_score)
            print("Écart entre les scores :", score_gap)
            print("Meilleur chunk :", best_result["chunk"]["content"])
        # Affichage des résultats
        first_relevant_rank = None

        for rank, result in enumerate(reranked_results, start=1):

            chunk = result["chunk"]

            relevant = is_relevant(
                result=result,
                relevant_sources=relevant_sources
            )

            if relevant and first_relevant_rank is None:
                first_relevant_rank = rank

            print(f"\n--- RANK {rank} ---")
            print("Score :", result["rerank_score"])
            print("Pertinent :", relevant)
            print("Page :", chunk.get("page"))
            print("Section :", chunk.get("section"))
            print("Contenu :", chunk["content"])

        # 6. Évaluation
        if not item["should_answer"]:
            print("\nQuestion sans réponse attendue.")
            print("Évaluation du retrieval ignorée.")
            continue

        recall = recall_at_k(
            results=reranked_results,
            relevant_sources=relevant_sources,
            k=5
        )

        mrr = reciprocal_rank(
            results=reranked_results,
            relevant_sources=relevant_sources
        )

        recall_scores.append(recall)
        mrr_scores.append(mrr)

        print("\n===== QUESTION METRICS =====")
        print("Premier rang pertinent :", first_relevant_rank)
        print(f"Recall@5 : {recall}")
        print(f"MRR : {mrr:.4f}")

    # 7. Résultats globaux
    print("\n===== FINAL RESULTS =====")

    if recall_scores:

        average_recall = sum(recall_scores) / len(recall_scores)
        average_mrr = mean_reciprocal_rank(mrr_scores)

        print(f"Questions évaluées : {len(recall_scores)}")
        print(f"Recall@5 moyen : {average_recall:.4f}")
        print(f"MRR moyen : {average_mrr:.4f}")

    else:
        print("Aucune question avec réponse attendue à évaluer.")


def display_results(title: str, results: list[dict], stage: str):
    print(f"\n===== {title} =====")

    for rank, result in enumerate(results, start=1):

        # Les résultats RRF contiennent le chunk dans result["chunk"].
        # Les résultats vectoriels et lexicaux sont directement des chunks.
        chunk = result.get("chunk", result)

        print(f"\n--- RANK {rank} ---")
        print("Chunk ID :", chunk.get("chunk_id"))
        print("Page :", chunk.get("page"))
        print("Section :", chunk.get("section"))
        print("Contenu :", chunk.get("content"))

        if stage == "rrf":
            print("RRF score :", result.get("rrf_score"))
            print("Vector rank :", result.get("vector_rank"))
            print("Keyword rank :", result.get("keyword_rank"))

if __name__ == "__main__":
    main()
    
