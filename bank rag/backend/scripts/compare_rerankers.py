from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evaluate_retrieval import (
    CANDIDATE_K,
    DEFAULT_DATASET,
    DEFAULT_OUTPUT_DIR,
    K_VALUES,
    TOP_K,
    evaluate_question,
    load_dataset,
)
from sentence_transformers import CrossEncoder
from sqlalchemy import text

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.evaluation.metrics import calculate_metrics
from app.retrieval.hybrid_search import search_hybrid_chunks
from app.retrieval.query_rewriter import build_lexical_query
from app.retrieval.reranker import CrossEncoderReranker

BGE_MODEL_NAME = "BAAI/bge-reranker-v2-m3"

STRATEGY_NAMES = (
    "vector",
    "lexical",
    "hybrid",
    "hybrid_reranked",
    "hybrid_bge_reranked",
)


def aggregate_comparison(
    question_results: list[dict[str, Any]],
) -> dict[str, dict[str, float]]:
    aggregates: dict[str, dict[str, float]] = {}

    for strategy in STRATEGY_NAMES:
        metric_names = question_results[0]["strategies"][strategy]["metrics"]
        aggregates[strategy] = {}

        for metric_name in metric_names:
            values = [
                result["strategies"][strategy]["metrics"][metric_name]
                for result in question_results
            ]
            aggregates[strategy][metric_name] = sum(values) / len(values)

    return aggregates


def export_comparison_csv(
    path: Path,
    question_results: list[dict[str, Any]],
) -> None:
    metric_names = [
        f"{metric}@{k}" for k in K_VALUES for metric in ("precision", "recall", "mrr", "ndcg")
    ]

    fieldnames = [
        "question_id",
        "question",
        "strategy",
        "retrieved_count",
        "retrieved_chunk_ids",
        "retrieved_pages",
        *metric_names,
    ]

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for question in question_results:
            for strategy, details in question["strategies"].items():
                row: dict[str, Any] = {
                    "question_id": question["question_id"],
                    "question": question["question"],
                    "strategy": strategy,
                    "retrieved_count": details["retrieved_count"],
                    "retrieved_chunk_ids": json.dumps(
                        details["retrieved_chunk_ids"],
                        ensure_ascii=False,
                    ),
                    "retrieved_pages": json.dumps(details["retrieved_pages"]),
                }
                row.update(details["metrics"])
                writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare mMARCO and BGE rerankers on the BNP Paribas dataset."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="Path to the JSON evaluation dataset.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory used for evaluation reports.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of answerable questions to evaluate.",
    )
    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be a positive integer.")

    dataset = load_dataset(args.dataset)
    all_answerable_questions = [
        question for question in dataset["questions"] if question["answerable"]
    ]

    if not all_answerable_questions:
        raise ValueError("The dataset contains no answerable questions.")

    questions = (
        all_answerable_questions[: args.limit]
        if args.limit is not None
        else all_answerable_questions
    )

    effective_from = datetime.fromisoformat(dataset["effective_from"]).replace(tzinfo=UTC)

    filters = {
        "bank_name": dataset.get("bank_name", "BNP Paribas"),
        "category": "tariffs",
        "language": dataset.get("language", "fr"),
        "effective_at": effective_from,
    }

    print("========== RERANKER COMPARISON ==========")
    print("Dataset:", args.dataset)
    print("Questions:", len(questions))
    print(
        "Excluded unanswerable questions:",
        len(dataset["questions"]) - len(all_answerable_questions),
    )
    print("K values:", K_VALUES)
    print("Top K:", TOP_K)
    print("Candidate K:", CANDIDATE_K)
    print("BGE model:", BGE_MODEL_NAME)

    embedding_generator = EmbeddingGenerator()

    print("\nLoading BGE reranker...")
    bge_model = CrossEncoder(BGE_MODEL_NAME, max_length=512)
    bge_reranker = CrossEncoderReranker(
        model_name=BGE_MODEL_NAME,
        max_length=512,
        model=bge_model,
    )

    question_results: list[dict[str, Any]] = []
    baseline_reranker = CrossEncoderReranker()

    with SessionLocal() as session:
        with session.begin():
            session.execute(text("SET TRANSACTION READ ONLY"))

            for index, question_data in enumerate(questions, start=1):
                question = question_data["question"]

                print(f"\n[{index}/{len(questions)}] {question_data['id']}: {question}")

                # Existing evaluation: Vector, Lexical, Hybrid and mMARCO.
                result = evaluate_question(
                    session,
                    question_data,
                    embedding_generator,
                    baseline_reranker,
                    filters,
                )

                # Recreate the same hybrid candidate set for BGE.
                embedding = embedding_generator.encode_queries([question])[0]
                candidates = search_hybrid_chunks(
                    session,
                    question,
                    embedding,
                    top_k=TOP_K,
                    candidate_k=CANDIDATE_K,
                    lexical_query=build_lexical_query(question),
                    **filters,
                )

                bge_results = bge_reranker.rerank_chunks(
                    question,
                    candidates,
                    top_k=TOP_K,
                )

                bge_ids = [str(item.result.chunk_id) for item in bge_results]
                bge_pages = [item.result.page_number for item in bge_results]

                result["strategies"]["hybrid_bge_reranked"] = {
                    "retrieved_count": len(bge_results),
                    "retrieved_chunk_ids": bge_ids,
                    "retrieved_pages": bge_pages,
                    "metrics": calculate_metrics(
                        bge_ids,
                        question_data["relevant_chunk_ids"],
                        ks=K_VALUES,
                    ),
                }

                question_results.append(result)

                for strategy in STRATEGY_NAMES:
                    metrics = result["strategies"][strategy]["metrics"]
                    print(
                        f"  {strategy:<22} "
                        f"Recall@10={metrics['recall@10']:.3f} "
                        f"MRR@10={metrics['mrr@10']:.3f} "
                        f"nDCG@10={metrics['ndcg@10']:.3f}"
                    )

    aggregates = aggregate_comparison(question_results)

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    json_path = args.output_dir / f"reranker_comparison_{timestamp}.json"
    csv_path = args.output_dir / f"reranker_comparison_{timestamp}.csv"

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": str(args.dataset),
        "bank_name": filters["bank_name"],
        "category": filters["category"],
        "language": filters["language"],
        "effective_at": effective_from.isoformat(),
        "embedding_model": "same as evaluate_retrieval.py",
        "baseline_reranker": "same as evaluate_retrieval.py",
        "comparison_reranker": BGE_MODEL_NAME,
        "top_k": TOP_K,
        "candidate_k": CANDIDATE_K,
        "k_values": list(K_VALUES),
        "answerable_question_count": len(question_results),
        "total_answerable_question_count": len(all_answerable_questions),
        "excluded_unanswerable_question_count": (
            len(dataset["questions"]) - len(all_answerable_questions)
        ),
        "aggregate_metrics": aggregates,
        "question_results": question_results,
    }

    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    export_comparison_csv(csv_path, question_results)

    print("\n========== AGGREGATE COMPARISON ==========")

    for strategy, metrics in aggregates.items():
        print(f"\n{strategy}")
        for metric_name in (
            "precision@1",
            "recall@3",
            "mrr@10",
            "recall@10",
            "ndcg@10",
        ):
            print(f"  {metric_name:<15} {metrics[metric_name]:.4f}")

    print("\n========== REPORTS ==========")
    print("JSON:", json_path)
    print("CSV: ", csv_path)
    print("\nComparison completed successfully.")


if __name__ == "__main__":
    main()
