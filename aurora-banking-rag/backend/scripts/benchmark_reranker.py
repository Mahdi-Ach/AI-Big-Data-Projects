
import json
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID

from app.db.session import SessionLocal
from app.models.chunk import Chunk
from app.retrieval.hybrid_search_service import hybrid_search
from app.retrieval.reranker_service import reranker_service

BANK_ID = UUID("69b9e3cd-7d48-4378-ac98-3d949c24fdd0")
DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "evaluation"
    / "datasets"
    / "aurora_banking_2025_2026.json"
)
CANDIDATE_K = 20
EVALUATION_K = (1, 3, 5, 10)


def load_dataset() -> list[dict[str, Any]]:
    """Load the retrieval evaluation dataset."""
    with DATASET_PATH.open(encoding="utf-8") as file:
        dataset = json.load(file)

    questions = dataset.get("questions")

    if not isinstance(questions, list):
        raise ValueError("Dataset must contain a questions list.")

    return questions


def calculate_metrics(
    ranked_chunks: list[Chunk],
    relevant_ids: set[str],
) -> dict[str, float]:
    """Calculate Recall@K and reciprocal rank for one question."""
    ranked_ids = [str(chunk.id) for chunk in ranked_chunks]

    relevant_positions = [
        index
        for index, chunk_id in enumerate(ranked_ids, start=1)
        if chunk_id in relevant_ids
    ]

    metrics: dict[str, float] = {}

    for k in EVALUATION_K:
        retrieved_relevant = sum(
            1 for chunk_id in ranked_ids[:k]
            if chunk_id in relevant_ids
        )
        metrics[f"recall@{k}"] = (
            retrieved_relevant / len(relevant_ids)
            if relevant_ids
            else 0.0
        )

    metrics["mrr"] = (
        1.0 / relevant_positions[0]
        if relevant_positions
        else 0.0
    )

    return metrics


def print_results(
    results: dict[str, list[dict[str, float]]],
) -> None:
    """Print average metrics for every ranking strategy."""
    metric_names = [
        "recall@1",
        "recall@3",
        "recall@5",
        "recall@10",
        "mrr",
    ]

    print("\n" + "=" * 76)
    print("AURORA BANKING RAG - RERANKER BENCHMARK")
    print("=" * 76)

    header = f"{'Strategy':<25}" + "".join(
        f"{metric:>10}" for metric in metric_names
    )
    print(header)
    print("-" * 76)

    for strategy, question_metrics in results.items():
        averages = {
            metric: sum(item[metric] for item in question_metrics)
            / len(question_metrics)
            for metric in metric_names
        }

        row = f"{strategy:<25}" + "".join(
            f"{averages[metric]:>10.3f}"
            for metric in metric_names
        )
        print(row)

    print("=" * 76)


def run_benchmark() -> None:
    """Evaluate hybrid, content-only and contextual rankings."""
    questions = load_dataset()

    results: dict[str, list[dict[str, float]]] = {
        "Hybrid": [],
        "Reranker content-only": [],
        "Reranker contextual": [],
    }

    with SessionLocal() as db:
        for question_data in questions:
            question_id = question_data["id"]
            query = question_data["question"]
            period_start = date.fromisoformat(
                question_data["period_start"]
            )
            period_end = date.fromisoformat(
                question_data["period_end"]
            )
            relevant_ids = set(question_data["relevant_chunk_ids"])

            candidates = hybrid_search(
                db=db,
                query=query,
                bank_id=BANK_ID,
                top_k=CANDIDATE_K,
                candidate_k=CANDIDATE_K,
                period_start=period_start,
                period_end=period_end,
            )

            chunks = [chunk for chunk, _ in candidates]

            if not chunks:
                print(f"{question_id}: aucun candidat trouvé.")
                for strategy in results:
                    results[strategy].append(
                        calculate_metrics([], relevant_ids)
                    )
                continue

            # Strategy 1: initial hybrid ranking.
            hybrid_ranking = chunks

            # Strategy 2: Cross-Encoder using chunk content only.
            content_pairs = [
                (query, chunk.content)
                for chunk in chunks
            ]

            content_scores = reranker_service.model.predict(
                content_pairs,
                show_progress_bar=False,
            )

            content_ranking = [
                chunk
                for chunk, _ in sorted(
                    zip(chunks, content_scores, strict=True),
                    key=lambda item: float(item[1]),
                    reverse=True,
                )
            ]

            # Strategy 3: Cross-Encoder using document context.
            contextual_pairs = [
                (query, reranker_service._build_document_context(chunk))
                for chunk in chunks
            ]

            contextual_scores = reranker_service.model.predict(
                contextual_pairs,
                show_progress_bar=False,
            )

            contextual_results = sorted(
                zip(chunks, contextual_scores, strict=True),
                key=lambda item: float(item[1]),
                reverse=True,
            )[:CANDIDATE_K]

            contextual_ranking = [
                chunk for chunk, _ in contextual_results
            ]

            results["Hybrid"].append(
                calculate_metrics(hybrid_ranking, relevant_ids)
            )
            results["Reranker content-only"].append(
                calculate_metrics(content_ranking, relevant_ids)
            )
            results["Reranker contextual"].append(
                calculate_metrics(contextual_ranking, relevant_ids)
            )

            print(
                f"{question_id}: "
                f"{len(chunks)} candidats, "
                f"{len(relevant_ids)} chunk(s) attendu(s)."
            )

    print_results(results)


if __name__ == "__main__":
    run_benchmark()
