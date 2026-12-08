from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, cast

from sqlalchemy import text

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import MODEL_NAME, EmbeddingGenerator
from app.evaluation.metrics import calculate_metrics
from app.retrieval.hybrid_search import search_hybrid_chunks
from app.retrieval.lexical_search import search_lexical_chunks
from app.retrieval.query_rewriter import build_lexical_query
from app.retrieval.reranked_search import search_reranked_chunks
from app.retrieval.reranker import RERANKER_MODEL_NAME, CrossEncoderReranker
from app.retrieval.vector_search import search_similar_chunks


class RetrievalResult(Protocol):
    chunk_id: Any
    page_number: int | None


DEFAULT_DATASET = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "evaluation"
    / "datasets"
    / "bnp_paribas_tariffs_2026.json"
)

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[1] / "artifacts" / "evaluation"

K_VALUES = (1, 3, 5, 10)
TOP_K = 10
CANDIDATE_K = 20


def load_dataset(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Evaluation dataset not found: {path}")

    raw_dataset: object = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(raw_dataset, dict):
        raise ValueError("Dataset root must be a JSON object.")

    if not isinstance(raw_dataset.get("questions"), list):
        raise ValueError("Dataset must contain a questions list.")

    return cast(dict[str, Any], raw_dataset)


def serialize_results(
    results: list[Any],
    strategy: str,
) -> list[RetrievalResult]:
    if strategy == "hybrid_reranked":
        return cast(
            list[RetrievalResult],
            [item.result for item in results],
        )

    return cast(list[RetrievalResult], results)


def evaluate_question(
    session: Any,
    question_data: dict[str, Any],
    embedding_generator: EmbeddingGenerator,
    reranker: CrossEncoderReranker,
    filters: dict[str, Any],
) -> dict[str, Any]:
    question = question_data["question"]
    embedding = embedding_generator.encode_queries([question])[0]
    lexical_query = build_lexical_query(question)

    vector_results = search_similar_chunks(
        session,
        embedding,
        top_k=TOP_K,
        **filters,
    )

    lexical_results = search_lexical_chunks(
        session,
        lexical_query,
        top_k=TOP_K,
        **filters,
    )

    hybrid_results = search_hybrid_chunks(
        session,
        question,
        embedding,
        top_k=TOP_K,
        candidate_k=CANDIDATE_K,
        lexical_query=lexical_query,
        **filters,
    )

    reranked_results = search_reranked_chunks(
        session,
        question,
        embedding,
        reranker=reranker,
        top_k=TOP_K,
        candidate_k=CANDIDATE_K,
        lexical_query=lexical_query,
        **filters,
    )

    strategies: dict[str, list[RetrievalResult]] = {
        "vector": serialize_results(vector_results, "vector"),
        "lexical": serialize_results(lexical_results, "lexical"),
        "hybrid": serialize_results(hybrid_results, "hybrid"),
        "hybrid_reranked": serialize_results(
            reranked_results,
            "hybrid_reranked",
        ),
    }

    relevant_ids = question_data["relevant_chunk_ids"]
    question_results: dict[str, Any] = {}

    for strategy_name, results in strategies.items():
        retrieved_ids = [str(item.chunk_id) for item in results]
        retrieved_pages = [item.page_number for item in results]

        metrics = calculate_metrics(
            retrieved_ids,
            relevant_ids,
            ks=K_VALUES,
        )

        question_results[strategy_name] = {
            "retrieved_count": len(results),
            "retrieved_chunk_ids": retrieved_ids,
            "retrieved_pages": retrieved_pages,
            "metrics": metrics,
        }

    return {
        "question_id": question_data["id"],
        "question": question,
        "relevant_chunk_ids": relevant_ids,
        "expected_pages": question_data["expected_pages"],
        "strategies": question_results,
    }


def aggregate_metrics(
    question_results: list[dict[str, Any]],
) -> dict[str, dict[str, float]]:
    strategy_names = (
        "vector",
        "lexical",
        "hybrid",
        "hybrid_reranked",
    )

    aggregates: dict[str, dict[str, float]] = {}

    for strategy in strategy_names:
        metric_names = question_results[0]["strategies"][strategy]["metrics"]
        aggregates[strategy] = {}

        for metric_name in metric_names:
            values = [
                result["strategies"][strategy]["metrics"][metric_name]
                for result in question_results
            ]
            aggregates[strategy][metric_name] = sum(values) / len(values)

    return aggregates


def export_csv(
    path: Path,
    question_results: list[dict[str, Any]],
) -> None:
    fieldnames = [
        "question_id",
        "question",
        "strategy",
        "retrieved_count",
        "retrieved_chunk_ids",
        "retrieved_pages",
        *[f"{metric}@{k}" for metric in ("precision", "recall", "mrr", "ndcg") for k in K_VALUES],
    ]

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for result in question_results:
            for strategy, details in result["strategies"].items():
                row = {
                    "question_id": result["question_id"],
                    "question": result["question"],
                    "strategy": strategy,
                    "retrieved_count": details["retrieved_count"],
                    "retrieved_chunk_ids": ";".join(details["retrieved_chunk_ids"]),
                    "retrieved_pages": ";".join(
                        str(page) if page is not None else "" for page in details["retrieved_pages"]
                    ),
                }
                row.update(details["metrics"])
                writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate BNP Paribas RAG retrieval strategies.")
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

    answerable_questions = (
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

    print("========== RETRIEVAL EVALUATION ==========")
    print("Dataset:", args.dataset)
    print("Bank:", filters["bank_name"])
    print("Category:", filters["category"])
    print("Language:", filters["language"])
    print("Effective at:", effective_from.isoformat())
    print("Answerable questions:", len(answerable_questions))
    print(
        "Excluded unanswerable questions:",
        len(dataset["questions"]) - len(all_answerable_questions),
    )
    print("K values:", K_VALUES)
    print("Top K:", TOP_K)
    print("Candidate K:", CANDIDATE_K)

    embedding_generator = EmbeddingGenerator()
    reranker = CrossEncoderReranker()

    question_results = []

    with SessionLocal() as session:
        with session.begin():
            session.execute(text("SET TRANSACTION READ ONLY"))

            for index, question_data in enumerate(answerable_questions, start=1):
                print(
                    f"\n[{index}/{len(answerable_questions)}] "
                    f"{question_data['id']}: {question_data['question']}"
                )

                result = evaluate_question(
                    session,
                    question_data,
                    embedding_generator,
                    reranker,
                    filters,
                )
                question_results.append(result)

                for strategy, details in result["strategies"].items():
                    print(
                        f"  {strategy:<18} "
                        f"Recall@10={details['metrics']['recall@10']:.3f} "
                        f"MRR@10={details['metrics']['mrr@10']:.3f}"
                    )

    aggregates = aggregate_metrics(question_results)

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    json_path = args.output_dir / f"retrieval_evaluation_{timestamp}.json"
    csv_path = args.output_dir / f"retrieval_evaluation_{timestamp}.csv"

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": str(args.dataset),
        "bank_name": filters["bank_name"],
        "category": filters["category"],
        "language": filters["language"],
        "effective_at": effective_from.isoformat(),
        "embedding_model": MODEL_NAME,
        "reranker_model": RERANKER_MODEL_NAME,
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
    export_csv(csv_path, question_results)

    print("\n========== AGGREGATE METRICS ==========")
    for strategy, metrics in aggregates.items():
        print(f"\n{strategy}")
        for metric_name, value in metrics.items():
            print(f"  {metric_name:<15} {value:.4f}")

    print("\n========== REPORTS ==========")
    print("JSON:", json_path)
    print("CSV: ", csv_path)
    print("\nEvaluation completed successfully.")


if __name__ == "__main__":
    main()
