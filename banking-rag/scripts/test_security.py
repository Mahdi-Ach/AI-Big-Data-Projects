
from app.security.hashing import hash_password, verify_password


def main():
    password = "BankingDemo@2026"

    hashed = hash_password(password)

    print("===== TEST HASHING =====")
    print("Mot de passe :", password)
    print("Hash :", hashed)

    print("\n===== TEST VERIFICATION =====")

    print(
        "Bon mot de passe :",
        verify_password(password, hashed)
    )

    print(
        "Mauvais mot de passe :",
        verify_password("WrongPassword", hashed)
    )


if __name__ == "__main__":
    main()
