
from app.retrieval.keyword_search import search_keyword_chunks


def main():

    question = "Combien coûte le Compte Essentiel par mois ?"

    print("===== KEYWORD DATABASE SEARCH =====")
    print("Question :", question)

    results = search_keyword_chunks(
        question=question,
        top_k=5
    )

    print("\n===== TOP 5 RESULTS =====")

    for index, result in enumerate(results, start=1):

        print(f"\n--- Result {index} ---")
        print("Chunk ID :", result["chunk_id"])
        print("Score :", round(result["score"], 4))
        print("Page :", result["page"])
        print("Section :", result["section"])
        print("Content :")
        print(result["content"])

    if not results:
        print("Aucun résultat trouvé.")


if __name__ == "__main__":
    main()
