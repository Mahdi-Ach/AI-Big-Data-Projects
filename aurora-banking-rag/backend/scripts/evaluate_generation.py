
import argparse
import json
import re
import unicodedata
from pathlib import Path
from uuid import UUID

from app.db.session import SessionLocal
from app.generation.generation_service import _is_abstention
from app.services.rag_service import answer_question

BANK_ID = UUID("69b9e3cd-7d48-4378-ac98-3d949c24fdd0")
DATASET_PATH = (
    Path(__file__).parent.parent
    / "tests"
    / "evaluation"
    / "datasets"
    / "aurora_banking_2025_2026.json"
)



def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    text = re.sub(r"\s+", " ", text)

    text = re.sub(
        r"(?<!\d)(\d+)\.00(?=\s*eur\b)",
        r"\1",
        text,
    )

    text = re.sub(
        r"\b(?:tarif|cotisation|facturation)\s+annuel(?:le)?\b"
        r"|\bannuellement\b",
        "par an",
        text,
    )

    return text.strip()

def fact_matches(fact: str, answer: str) -> bool:
    normalized_fact = normalize(fact)
    normalized_answer = normalize(answer)

    if normalized_fact in normalized_answer:
        return True

    alternatives = {
        "revenus reguliers": [
            r"revenus .{0,40} reguliers",
        ],
    }

    return any(
        re.search(pattern, normalized_answer)
        for pattern in alternatives.get(normalized_fact, [])
    )

def evaluate(question_ids: list[str] | None = None) -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8-sig"))
    all_questions = dataset["questions"]

    if question_ids:
        requested_ids = {item.upper() for item in question_ids}
        available_ids = {item["id"].upper() for item in all_questions}
        unknown_ids = requested_ids - available_ids

        if unknown_ids:
            raise ValueError(
                f"Identifiants inconnus : {', '.join(sorted(unknown_ids))}"
            )

        questions = [
            item for item in all_questions
            if item["id"].upper() in requested_ids
        ]
    else:
        questions = all_questions

    total_facts = 0
    matched_facts = 0
    abstention_correct = 0
    source_correct = 0
    total_prompt_tokens = 0
    total_completion_tokens = 0
    token_questions = 0
    completed = 0
    errors = 0

    print("=" * 70)
    print("EVALUATION GENERATION - BANQUE AURORE")
    print("Dataset :", dataset.get("version"))
    print("Questions sélectionnées :", len(questions))
    print("=" * 70)

    with SessionLocal() as db:
        for index, item in enumerate(questions, start=1):
            question_id = item["id"]
            question = item["question"]
            expected_facts = item["expected_facts"]
            expected_sources = item["expected_sources"]
            should_abstain = item["should_abstain"]

            print(f"\n[{index}/{len(questions)}] {question_id}")
            print("Question :", question)

            try:
                result = answer_question(
                    db=db,
                    question=question,
                    bank_id=BANK_ID,
                    top_k=5,
                    candidate_k=20,
                    max_context_chunks=10,
                )
            except Exception as exc:
                errors += 1
                total_facts += len(expected_facts)
                print("ERREUR :", type(exc).__name__, "-", str(exc))
                continue

            completed += 1
            answer = result.answer
            is_abstention = _is_abstention(answer)

            print("Modèle :", result.model)
            print("Réponse :", answer)

            question_facts_ok = 0

            for fact in expected_facts:
                total_facts += 1

                if fact_matches(fact, answer):
                    matched_facts += 1
                    question_facts_ok += 1
                    print(f"  [OK] Fait : {fact}")
                else:
                    print(f"  [MANQUANT] Fait : {fact}")

            abstention_ok = is_abstention == should_abstain

            if abstention_ok:
                abstention_correct += 1

            print(
                "Abstention :",
                "OK" if abstention_ok else "ECHEC",
                f"(attendu={should_abstain}, obtenu={is_abstention})",
            )

            actual_sources = {
                (source.document_title, source.version_number)
                for source in result.sources
            }

            expected_source_keys = {
                (source["document_title"], source["version_number"])
                for source in expected_sources
            }

            source_ok = (
                expected_source_keys.issubset(actual_sources)
                if expected_source_keys
                else not result.sources
            )

            if source_ok:
                source_correct += 1

            print("Sources :", "OK" if source_ok else "ECHEC")

            if expected_source_keys - actual_sources:
                print(
                    "  Sources manquantes :",
                    expected_source_keys - actual_sources,
                )

            if (
                result.prompt_tokens is not None
                or result.completion_tokens is not None
            ):
                total_prompt_tokens += result.prompt_tokens or 0
                total_completion_tokens += result.completion_tokens or 0
                token_questions += 1

            print(
                f"Faits : {question_facts_ok}/{len(expected_facts)}"
            )

    print("\n" + "=" * 70)
    print("RESULTATS")
    print("=" * 70)
    print("Questions réussies :", completed)
    print("Questions en erreur :", errors)
    if not questions:
        print("Aucune question à évaluer.")
        return

    fact_accuracy = (
        matched_facts / total_facts * 100
        if total_facts else 100.0
    )
    abstention_accuracy = abstention_correct / len(questions) * 100

    source_accuracy = source_correct / len(questions) * 100

    print(
        f"Fact Accuracy       : {fact_accuracy:.2f}% "
        f"({matched_facts}/{total_facts})"
    )
    print(
        f"Abstention Accuracy : {abstention_accuracy:.2f}% "
        f"({abstention_correct}/{len(questions)})"
    )
    print(
        f"Source Accuracy     : {source_accuracy:.2f}% "
        f"({source_correct}/{len(questions)})"
    )

    global_score = (
        fact_accuracy + abstention_accuracy + source_accuracy
    ) / 3

    print(f"\nGlobal Score        : {global_score:.2f}%")

    if token_questions:
        print("Tokens prompt total :", total_prompt_tokens)
        print("Tokens réponse total :", total_completion_tokens)
        print(
            "Tokens moyens/question :",
            round(
                (total_prompt_tokens + total_completion_tokens)
                / token_questions
            ),
        )

    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Évaluer les réponses du RAG bancaire."
    )
    parser.add_argument(
        "--question-ids",
        nargs="+",
        help="Identifiants des questions à évaluer, par exemple Q05 Q06.",
    )
    args = parser.parse_args()

    evaluate(args.question_ids)
