
from app.retrieval.retriever import HybridRetriever

retriever = HybridRetriever()

questions = [
    "Comment ouvrir un compte ?",
    "Combien coûte le Compte Essentiel ?",
    "dsq",
    "Quelle est la recette du couscous ?",
]

for question in questions:
    print("\n" + "=" * 70)
    print("QUESTION :", question)

    results = retriever.retrieve(
        question=question,
        top_k=5,
        candidate_k=10,
        document_mode="all"
    )

    if not results:
        print("Aucun résultat.")
        continue

    for index, result in enumerate(results, start=1):
        print(f"\nRésultat {index}")
        print("Score CrossEncoder :", result["cross_encoder_score"])
        print("Bonus lexical :", result["lexical_bonus"])
        print("Bonus exact :", result["exact_bonus"])
        print("Score final :", result["rerank_score"])
        print("Contenu :", result["chunk"]["content"][:250])
