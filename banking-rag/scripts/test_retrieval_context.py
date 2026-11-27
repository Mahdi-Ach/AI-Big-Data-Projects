
from datetime import date

from app.retrieval.retriever import HybridRetriever


def main():
    retriever = HybridRetriever()

    question = "Combien coûte le Compte Essentiel par mois ?"

    context_data = retriever.retrieve_context(
        question=question,
        top_k=5,
        candidate_k=10,
        document_mode="historical",
        reference_date=date(2026, 11, 26)
    )

    print("===== RETRIEVAL + CONTEXT BUILDER =====")
    print("Question :", question)
    print("Nombre de sources :", len(context_data["sources"]))
    print("Taille du contexte :", context_data["context_size"])

    print("\n===== CONTEXTE =====")
    print(context_data["context"])

    print("\n===== SOURCES =====")

    for source in context_data["sources"]:
        print(source)


if __name__ == "__main__":
    main()
