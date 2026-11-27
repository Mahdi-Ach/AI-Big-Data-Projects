
from app.database.connection import get_connection


def create_user(email: str, password_hash: str) -> dict | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (email, password_hash)
                VALUES (%s, %s)
                RETURNING user_id, email, role, is_active, created_at
                """,
                (email, password_hash),
            )

            user = cursor.fetchone()

            if user is None:
                return None

            return {
                "user_id": str(user[0]),
                "email": user[1],
                "role": user[2],
                "is_active": user[3],
                "created_at": user[4],
            }


def get_user_by_email(email: str) -> dict | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, email, password_hash, role, is_active
                FROM users
                WHERE email = %s
                """,
                (email,),
            )

            user = cursor.fetchone()

            if user is None:
                return None

            return {
                "user_id": str(user[0]),
                "email": user[1],
                "password_hash": user[2],
                "role": user[3],
                "is_active": user[4],
            }
