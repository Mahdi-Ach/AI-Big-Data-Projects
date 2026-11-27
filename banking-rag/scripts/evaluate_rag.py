
from app.embeddings.encoder import EmbeddingEncoder
from app.retrieval.vector_search import search_similar_chunks
from app.retrieval.keyword_search import search_keyword_chunks
from app.retrieval.hybrid_search import reciprocal_rank_fusion
from app.retrieval.reranker import Reranker
from app.retrieval.confidence import assess_retrieval_confidence

from app.generation.context_builder import build_context
from app.generation.answer import generate_grounded_answer

from app.evaluation.dataset import load_evaluation_dataset
from app.evaluation.metrics import (
    is_answer_complete,
    is_citation_valid,
    is_generation_successful,
    calculate_abstention_rate
)

def main():

    dataset = load_evaluation_dataset(
        "data/evaluation/questions.json"
    )

    encoder = EmbeddingEncoder()
    reranker = Reranker()

    results = []

    generation_success = []
    citation_validity = []
    answer_completeness = []

    print("\n===== ÉVALUATION RAG =====")
    print("Nombre de questions :", len(dataset))

    for item in dataset:

        question_id = item["id"]
        question = item["question"]
        expected = item["should_answer"]

        print("\n" + "=" * 60)
        print(f"QUESTION {question_id} : {question}")
        print("Réponse attendue :", expected)

        # 1. Vector Search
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
        reranked_results = reranker.rerank(
            question=question,
            results=hybrid_results,
            top_k=5
        )
        if item["id"] == 3:
            print("\n===== CHUNKS RERANKÉS - QUESTION 3 =====")

            for result in reranked_results:
                chunk = result.get("chunk", result)

                print("\n--- CHUNK ---")
                print("Contenu :", chunk.get("content"))
                print("Score :", result.get("rerank_score"))
                print("Metadata :", chunk.get("metadata"))
        # 5. Retrieval Confidence
        confidence = assess_retrieval_confidence(
            reranked_results
        )

        predicted = confidence["can_answer"]

        print("\nPeut répondre :", predicted)
        print("Meilleur score :", confidence["best_score"])
        print("Raison :", confidence["reason"])

        # 6. Comparaison avec le résultat attendu
        correct_decision = predicted == expected

        print("Décision correcte :", correct_decision)


        answer_result = None

        generation_ok = False
        citation_ok = False
        answer_complete = False

        # Génération uniquement si autorisée
        if predicted:

            context_data = build_context(reranked_results)
            if question_id in [1, 3, 4]:
                print("\n===== CONTEXT DATA =====")
                print("SOURCES :", context_data["sources"])
                print("CONTEXT :", context_data["context"])
            answer_result = generate_grounded_answer(
                question=question,
                context_data=context_data
            )

            answer = answer_result["answer"]

            generation_ok = is_generation_successful(answer_result)

            citation_ok = is_citation_valid(answer_result)

            expected_answer = item["expected_answer"]

            if expected_answer:
                answer_complete = is_answer_complete(
                    answer,
                    expected_answer
                )

            print("\nRéponse :", answer)
            print("Génération réussie :", generation_ok)
            print("Citation valide :", citation_ok)
            print("Réponse complète :", answer_complete)

            print(
                "Citation manquante :",
                answer_result["citation_missing"]
            )
            print(
                "Citations invalides :",
                answer_result["invalid_citations"]
            )

            generation_success.append(generation_ok)
            citation_validity.append(citation_ok)

            if expected:
                answer_completeness.append(answer_complete)

        else:
            print(
                "\nRéponse : Je ne dispose pas "
                "d'informations suffisantes."
            )


        results.append({
            "id": question_id,
            "expected": expected,
            "predicted": predicted,
            "correct": correct_decision,
            "answer": answer_result,
            "generation_success": generation_ok,
            "citation_valid": citation_ok,
            "answer_complete": answer_complete
        })

    # 8. Calcul des métriques
    tp = sum(
        1 for r in results
        if r["expected"] and r["predicted"]
    )

    tn = sum(
        1 for r in results
        if not r["expected"] and not r["predicted"]
    )

    fp = sum(
        1 for r in results
        if not r["expected"] and r["predicted"]
    )

    fn = sum(
        1 for r in results
        if r["expected"] and not r["predicted"]
    )

    total = len(results)
    accuracy = (tp + tn) / total if total else 0
    generation_rate = (
        sum(generation_success) / len(generation_success)
        if generation_success else 0
    )

    citation_rate = (
        sum(citation_validity) / len(citation_validity)
        if citation_validity else 0
    )

    completeness_rate = (
        sum(answer_completeness) / len(answer_completeness)
        if answer_completeness else 0
    )

    abstention_rate = calculate_abstention_rate(
        [r["predicted"] for r in results]
    )
    print(f"Accuracy : {accuracy:.2%}")
    print(f"Taux de génération réussie : {generation_rate:.2%}")
    print(f"Taux de citations valides : {citation_rate:.2%}")
    print(f"Taux de réponses complètes : {completeness_rate:.2%}")
    print(f"Taux de refus : {abstention_rate:.2%}")
    print("\n" + "=" * 60)
    print("===== RÉSULTATS DE L'ÉVALUATION =====")

    print("Questions évaluées :", total)
    print("True Positives :", tp)
    print("True Negatives :", tn)
    print("False Positives :", fp)
    print("False Negatives :", fn)
    print(f"Accuracy : {accuracy:.2%}")


if __name__ == "__main__":
    main()