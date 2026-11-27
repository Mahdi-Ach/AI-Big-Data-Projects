from datetime import date

from app.assistant import BankingAssistant


def main():
    assistant = BankingAssistant()

    question = "Combien coûte le Compte Essentiel par mois ?"

    result = assistant.ask(
        question=question,
        document_mode="historical",
        reference_date=date(2026, 11, 26)
    )

    print("===== BANKING KNOWLEDGE ASSISTANT =====")
    print("\nQuestion :", question)
    print("\n===== RÉPONSE =====")
    print(result["answer"])

    print("\n===== SOURCES UTILISÉES =====")

    for source in result["sources"]:
        print(
            source["source"],
            "| Page :", source["page"],
            "| Version :", source["document_version"]
        )

    print("\nTaille du contexte :", result["context_size"])


if __name__ == "__main__":
    main()