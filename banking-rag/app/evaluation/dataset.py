
import json
from pathlib import Path


REQUIRED_FIELDS = {
    "id",
    "question",
    "expected_answer",
    "relevant_sources",
    "should_answer",
    "expected_status"
}


def load_evaluation_dataset(file_path: str) -> list[dict]:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Dataset introuvable : {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError(
            "Le dataset doit être une liste de questions."
        )

    used_ids = set()

    for index, item in enumerate(dataset):

        # 1. Vérification de l'entrée
        if not isinstance(item, dict):
            raise ValueError(
                f"Entrée invalide à la position {index}."
            )

        # 2. Vérification des champs obligatoires
        missing_fields = REQUIRED_FIELDS - item.keys()

        if missing_fields:
            raise ValueError(
                f"Champs manquants à la position {index} : {missing_fields}"
            )

        # 3. Vérification de l'identifiant
        question_id = item["id"]

        if not isinstance(question_id, int) or isinstance(question_id, bool):
            raise ValueError("L'identifiant doit être un entier.")

        if question_id in used_ids:
            raise ValueError(f"Identifiant dupliqué : {question_id}")

        used_ids.add(question_id)

        # 4. Vérification de la question
        if not isinstance(item["question"], str) or not item["question"].strip():
            raise ValueError("Question vide ou invalide.")

        # 5. Vérification de should_answer
        if not isinstance(item["should_answer"], bool):
            raise ValueError("should_answer doit être un booléen.")

        # 6. Vérification des sources pertinentes
        if not isinstance(item["relevant_sources"], list):
            raise ValueError("relevant_sources doit être une liste.")

        for source in item["relevant_sources"]:

            if not isinstance(source, dict):
                raise ValueError("Chaque source doit être un dictionnaire.")

            if (
                not isinstance(source.get("source"), str)
                or not source["source"].strip()
            ):
                raise ValueError("Nom de source invalide.")

            if (
                not isinstance(source.get("page"), int)
                or isinstance(source.get("page"), bool)
                or source["page"] < 1
            ):
                raise ValueError("Numéro de page invalide.")

            if (
                not isinstance(source.get("match_text"), str)
                or not source["match_text"].strip()
            ):
                raise ValueError("match_text manquant ou invalide.")

        # 7. Cohérence entre réponse attendue et sources
        if item["should_answer"] and not item["relevant_sources"]:
            raise ValueError(
                "Une question répondable doit avoir au moins une source pertinente."
            )

        if not item["should_answer"] and item["relevant_sources"]:
            raise ValueError(
                "Une question non répondable ne doit pas avoir de source pertinente."
            )

        # 8. Vérification de la réponse attendue
        expected_answer = item["expected_answer"]

        if item["should_answer"]:
            if not isinstance(expected_answer, str) or not expected_answer.strip():
                raise ValueError(
                    "Une question répondable doit avoir une réponse attendue."
                )
        elif expected_answer is not None:
            raise ValueError(
                "Une question non répondable doit avoir expected_answer = null."
            )

    return dataset
