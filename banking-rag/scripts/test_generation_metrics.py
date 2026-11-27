
from app.evaluation.metrics import (
    is_answer_complete,
    is_citation_valid,
    is_generation_successful,
    calculate_abstention_rate
)

answer = "Le Compte Essentiel coûte 1,50 EUR par mois."

answer_result = {
    "answer": answer,
    "sources": [
        {
            "source": "tarifs_particuliers_2025.pdf",
            "page": 1
        }
    ],
    "citation_missing": False,
    "invalid_citations": []
}

print("===== TEST GENERATION METRICS =====")

print(
    "Réponse complète :",
    is_answer_complete(answer, "1,50 EUR par mois")
)

print(
    "Citation valide :",
    is_citation_valid(answer_result)
)

print(
    "Génération réussie :",
    is_generation_successful(answer_result)
)

print(
    "Taux de refus :",
    calculate_abstention_rate([True, False, False, False])
)
