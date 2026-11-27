
import jwt

from app.security.jwt_handler import (
    create_access_token,
    decode_access_token
)


def main():

    print("===== TEST JWT =====")

    # 1. Création du token
    token = create_access_token(
        user_id="user_001",
        role="USER"
    )

    print("\nToken généré :", token[:30] + "...")

    # 2. Décodage du token
    payload = decode_access_token(token)

    print("\n===== VALIDATION =====")
    print("Payload :", payload)

    assert payload is not None
    assert payload["sub"] == "user_001"
    assert payload["role"] == "USER"

    print("Token valide : True")

    # 3. Token invalide
    invalid_payload = decode_access_token("invalid.token.value")

    print(
        "Token invalide rejeté :",
        invalid_payload is None
    )

    assert invalid_payload is None

    # 4. Modification du token
    parts = token.split(".")
    tampered_token = parts[0] + "." + parts[1] + ".invalidsignature"

    tampered_payload = decode_access_token(tampered_token)

    print(
        "Token modifié rejeté :",
        tampered_payload is None
    )

    assert tampered_payload is None

    print("\n===== TOUS LES TESTS RÉUSSIS =====")


if __name__ == "__main__":
    main()
