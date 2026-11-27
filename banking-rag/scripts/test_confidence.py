
from app.retrieval.confidence import assess_retrieval_confidence


# Simulation d'une question répondable
relevant_results = [
    {"rerank_score": 6.84}
]

# Simulation d'une question non répondable
irrelevant_results = [
    {"rerank_score": -1.93}
]

print("===== QUESTION RÉPONDABLE =====")
print(assess_retrieval_confidence(relevant_results))

print("\n===== QUESTION NON RÉPONDABLE =====")
print(assess_retrieval_confidence(irrelevant_results))

print("\n===== AUCUN RÉSULTAT =====")
print(assess_retrieval_confidence([]))
