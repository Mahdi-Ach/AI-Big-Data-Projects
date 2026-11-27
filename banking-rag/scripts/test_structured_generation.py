
from app.generation.structured_answer import build_structured_answer, parse_structured_content
from app.generation.structured_answer import extract_structured_data

context_data = {
    "context": """
[SOURCE_ID: S1]
[SOURCE: tarifs_particuliers_2025.pdf]
[PAGE: 2]
[SECTION: 4. Virements]
[DOCUMENT STATUS: expired]
[VERSION: 2025.2]
[VALIDITY: 2025-01-01 to 2025-12-31]
[FICTIONAL DOCUMENT: True]
[CONTENT]
Section : 4. Virements
Type de virement : Virement SEPA classique en ligne
Essentiel : Gratuit
Confort : Gratuit
Premium : Gratuit
""",
    "sources": [
        {
            "source_id": "S1",
            "source": "tarifs_particuliers_2025.pdf",
            "page": 2,
            "section": "4. Virements",
            "is_fictional": True,
            "document_status": "expired",
            "document_version": "2025.2",
            "valid_from": "2025-01-01",
            "valid_until": "2025-12-31"
        }
    ]
}


question = "Combien coûte un virement SEPA classique en ligne ?"

result = build_structured_answer(question, context_data)

print("\n===== RÉPONSE STRUCTURÉE =====")

if result:
    print(result["answer"])
    print("\nMéthode :", result["generation_method"])
    print("Citations :", result["sources"])
else:
    print("Aucune réponse structurée trouvée.")

print("\n===== TEST DE CORRESPONDANCE DES VIREMENTS =====")

transfer_content = """
Section : 4. Virements
Type de virement : Virement SEPA classique en ligne
Essentiel : Gratuit
Confort : Gratuit
Premium : Gratuit
"""

transfer_fields = parse_structured_content(transfer_content)

test_questions = [
    "Combien coûte une opposition sur carte perdue ?",
    "Combien coûte une opposition sur carte bancaire ?",
    "Quel est le tarif pour bloquer une carte volée ?",
]

for question in test_questions:

    result = extract_structured_data(
        question,
        transfer_fields
    )

    print("\nQuestion :", question)
    print("Résultat :", result)
opposition_content = """
Section : 6. Services divers
Service : Opposition sur carte perdue ou volee
Tarif : Gratuit
"""

opposition_fields = parse_structured_content(opposition_content)

test_questions = [
    "Combien coûte une opposition sur carte perdue ?",
    "Combien coûte une opposition sur carte bancaire ?",
    "Quel est le tarif pour bloquer une carte volée ?",
]

print("\n===== TEST DE CORRESPONDANCE DES OPPOSITIONS =====")

for question in test_questions:
    result = extract_structured_data(question, opposition_fields)

    print(f"\nQuestion : {question}")
    print(f"Résultat : {result}")