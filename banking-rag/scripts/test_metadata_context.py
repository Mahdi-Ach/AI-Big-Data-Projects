from datetime import date

from app.retrieval.retriever import HybridRetriever
from app.generation.context_builder import build_context

retriever = HybridRetriever()

results = retriever.retrieve(
    question="combien de Tenue de compte pour un compte Compte Essentiel en 2026 ?",
    top_k=5,
    candidate_k=20,
    document_mode="all",
    reference_date=date(2026, 11, 27),
    user_role="ADMIN"
)

context_data = build_context(results)

print("\n========== CONTEXTE ==========")
print(context_data["context"])

print("\n========== SOURCES ==========")

for source in context_data["sources"]:
    print(source)