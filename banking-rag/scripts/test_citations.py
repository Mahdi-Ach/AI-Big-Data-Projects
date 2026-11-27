from app.generation.answer import validate_citations


sources = [
    {
        "source_id": "S1",
        "source": "tarifs_particuliers_2025.pdf",
        "page": 1,
        "document_version": "2025.2"
    },
    {
        "source_id": "S2",
        "source": "tarifs_particuliers_2025.pdf",
        "page": 2,
        "document_version": "2025.2"
    }
]

answer = "Le Compte Essentiel coûte 1,50 EUR par mois [S1]."

result = validate_citations(answer, sources)

print("Sources valides :", result["sources"])
print("Citations invalides :", result["invalid_citations"])
print("Citation manquante :", result["citation_missing"])