
from app.generation.structured_answer import (
    parse_structured_content,
    find_matching_field
)

from app.generation.structured_answer import extract_structured_data
examples = [
    """
    Section : 1. Comptes
    Compte : Compte Essentiel
    Tenue de compte (par mois) : 1,50 EUR
    Carte incluse : Non (carte en option)
    """,

    """
    Section : 4. Virements
    Type de virement : Virement SEPA classique en ligne
    Essentiel : Gratuit
    Confort : Gratuit
    Premium : Gratuit
    """,

    """
    Section : 6. Services divers
    Service : Opposition sur carte perdue ou volee
    Tarif : Gratuit
    """
]


# Test 1 : extraction des champs
for index, content in enumerate(examples, start=1):

    print(f"\n===== EXEMPLE {index} =====")

    fields = parse_structured_content(content)

    for key, value in fields.items():
        print(f"{key} -> {value}")


# Test 2 : sélection du champ
print("\n===== TEST SÉLECTION DU CHAMP =====")

content = """
Section : 1. Comptes
Compte : Compte Essentiel
Tenue de compte (par mois) : 1,50 EUR
Carte incluse : Non
"""

fields = parse_structured_content(content)

question = "Combien coûte le Compte Essentiel par mois ?"

result = find_matching_field(question, fields)

print("Question :", question)
print("Résultat :", result)

expected = ("Tenue de compte (par mois)", "1,50 EUR")

if result == expected:
    print("TEST RÉUSSI")
else:
    print("TEST ÉCHOUÉ")

print("\n===== TEST GÉNÉRATION STRUCTURÉE =====")

questions = [
    (
        "Combien coûte le Compte Essentiel par mois ?",
        examples[0]
    ),
    (
        "Combien coûte un virement SEPA classique en ligne ?",
        examples[1]
    ),
    (
        "Combien coûte une opposition sur carte perdue ?",
        examples[2]
    )
]

for question, content in questions:

    fields = parse_structured_content(content)

    result = extract_structured_data(question, fields)

    print("\nQuestion :", question)
    print("Résultat :", result)
