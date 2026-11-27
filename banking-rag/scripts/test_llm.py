from app.generation.llm import generate_answer


def main():
    question = "Explique-moi simplement ce qu'est un crédit immobilier bancaire."

    print("===== BANKING RAG - LLM TEST =====")
    print(f"\nQuestion : {question}")

    answer = generate_answer(question)

    print("\nRéponse du modèle :")
    print(answer)


if __name__ == "__main__":
    main()
