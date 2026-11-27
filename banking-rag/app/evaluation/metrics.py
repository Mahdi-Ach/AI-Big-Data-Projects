
def is_answer_complete(
    answer: str,
    expected_answer: str | None
) -> bool:
    """
    Vérifie si la réponse contient l'information attendue.
    Première version basée sur une comparaison textuelle.
    """

    if not expected_answer or not answer:
        return False

    return expected_answer.casefold() in answer.casefold()


def is_citation_valid(answer_result: dict) -> bool:
    """
    Vérifie que la réponse contient au moins une source valide
    et aucune citation invalide.
    """

    if not answer_result:
        return False

    return (
        not answer_result.get("citation_missing", True)
        and not answer_result.get("invalid_citations", [])
        and bool(answer_result.get("sources", []))
    )


def is_generation_successful(answer_result: dict) -> bool:
    """
    Vérifie que la génération a produit une réponse exploitable.
    """

    if not answer_result:
        return False

    answer = answer_result.get("answer", "")

    if not isinstance(answer, str) or not answer.strip():
        return False

    refusal_messages = [
        "je ne peux pas fournir une réponse vérifiée",
        "je ne dispose pas d'informations suffisantes"
    ]

    if any(
        message in answer.casefold()
        for message in refusal_messages
    ):
        return False

    return True


def calculate_abstention_rate(
    predicted_answers: list[bool]
) -> float:
    """
    Calcule la proportion de questions refusées par le système.
    """

    if not predicted_answers:
        return 0.0

    abstentions = sum(
        1 for predicted in predicted_answers
        if not predicted
    )

    return abstentions / len(predicted_answers)
