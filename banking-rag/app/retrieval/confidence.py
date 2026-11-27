def assess_retrieval_confidence(
    reranked_results: list[dict],
    minimum_score: float = -1.0
) -> dict:
    """
    Évalue la pertinence du meilleur résultat avec le score final
    du reranker, incluant les bonus lexicaux.
    """

    if not reranked_results:
        return {
            "can_answer": False,
            "reason": "Aucun document pertinent trouvé.",
            "best_score": None,
            "cross_encoder_score": None
        }

    best_result = reranked_results[0]

    best_score = float(
        best_result.get("rerank_score", float("-inf"))
    )

    cross_encoder_score = float(
        best_result.get("cross_encoder_score", float("-inf"))
    )

    can_answer = best_score > minimum_score

    return {
        "can_answer": can_answer,
        "reason": (
            "Un document potentiellement pertinent a été trouvé."
            if can_answer
            else "Les documents récupérés ne semblent pas suffisamment pertinents."
        ),
        "best_score": best_score,
        "cross_encoder_score": cross_encoder_score
    }