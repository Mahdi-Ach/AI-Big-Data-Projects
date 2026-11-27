
from app.database.connection import get_connection


def main():
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        current_database(),
                        current_user,
                        version()
                """)

                result = cursor.fetchone()

                print("===== DATABASE CONNECTION =====")
                print("Database :", result[0])
                print("User :", result[1])
                print("PostgreSQL :", result[2].split(",")[0])

        print("\nConnexion PostgreSQL réussie.")

    except Exception as error:
        print("Erreur de connexion :", error)


if __name__ == "__main__":
    main()
