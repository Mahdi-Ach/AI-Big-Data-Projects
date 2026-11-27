
from app.database.user_repository import get_user_by_email
from app.database.conversation_repository import (
    create_conversation,
    get_conversation,
    list_conversations,
    add_message,
    get_messages,
)

EMAIL = input("Email du compte de test : ").strip().lower()

user = get_user_by_email(EMAIL)

if user is None:
    raise SystemExit("Utilisateur introuvable.")

user_id = user["user_id"]

print("\n1. Création d'une conversation")

conversation = create_conversation(
    user_id=user_id,
    title="Test historique bancaire",
)

conversation_id = conversation["id"]

print("Conversation créée :", conversation_id)

print("\n2. Enregistrement d'un message utilisateur")

add_message(
    conversation_id=conversation_id,
    role="USER",
    content="Combien coûte le Compte Essentiel ?",
)

print("Message utilisateur enregistré.")

print("\n3. Enregistrement d'une réponse assistant")

add_message(
    conversation_id=conversation_id,
    role="ASSISTANT",
    content="Le tarif indiqué est de 1,50 EUR par mois.",
    sources=[
        {
            "source": "tarifs_particuliers_2025.pdf",
            "page": 1,
        }
    ],
    warnings=["Document fictif", "Document expiré"],
)

print("Réponse enregistrée.")

print("\n4. Récupération de la conversation")

result = get_conversation(conversation_id, user_id)
print(result)

print("\n5. Récupération des messages")

messages = get_messages(conversation_id, user_id)

for message in messages:
    print(message["role"], ":", message["content"])

print("\n6. Liste des conversations")

for item in list_conversations(user_id):
    print(item["title"], item["id"])

print("\nTEST TERMINÉ")
