
import getpass

from app.database.user_repository import get_user_by_email
from app.database.connection import get_connection


def main():
    email = input("Email du futur administrateur : ").strip().lower()

    user = get_user_by_email(email)

    if user is None:
        print("Utilisateur introuvable. Inscris-le d'abord.")
        return

    if user["role"] == "ADMIN":
        print("Cet utilisateur est déjà administrateur.")
        return

    confirmation = input(
        f"Promouvoir {email} en ADMIN ? (oui/non) : "
    ).strip().lower()

    if confirmation != "oui":
        print("Opération annulée.")
        return

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE users
                SET role = 'ADMIN'
                WHERE email = %s
                """,
                (email,),
            )

    print(f"{email} est maintenant ADMIN.")


if __name__ == "__main__":
    main()
