
from app.database.connection import get_connection


def create_conversation(user_id: str, title: str) -> dict:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO conversations (user_id, title)
                VALUES (%s, %s)
                RETURNING id, user_id, title, created_at, updated_at
                """,
                (user_id, title),
            )

            row = cursor.fetchone()

            return {
                "id": str(row[0]),
                "user_id": str(row[1]),
                "title": row[2],
                "created_at": row[3],
                "updated_at": row[4],
            }


def get_conversation(conversation_id: str, user_id: str) -> dict | None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, user_id, title, created_at, updated_at
                FROM conversations
                WHERE id = %s AND user_id = %s
                """,
                (conversation_id, user_id),
            )

            row = cursor.fetchone()

            if row is None:
                return None

            return {
                "id": str(row[0]),
                "user_id": str(row[1]),
                "title": row[2],
                "created_at": row[3],
                "updated_at": row[4],
            }


def list_conversations(user_id: str) -> list[dict]:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE user_id = %s
                ORDER BY updated_at DESC
                """,
                (user_id,),
            )

            rows = cursor.fetchall()

            return [
                {
                    "id": str(row[0]),
                    "title": row[1],
                    "created_at": row[2],
                    "updated_at": row[3],
                }
                for row in rows
            ]


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    sources: list | None = None,
    warnings: list | None = None,
) -> dict:
    if role not in ("USER", "ASSISTANT"):
        raise ValueError("Rôle de message invalide.")

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO messages (
                    conversation_id, role, content, sources, warnings
                )
                VALUES (%s, %s, %s, %s::jsonb, %s::jsonb)
                RETURNING id, conversation_id, role, content,
                          sources, warnings, created_at
                """,
                (
                    conversation_id,
                    role,
                    content,
                    __import__("json").dumps(sources or []),
                    __import__("json").dumps(warnings or []),
                ),
            )

            row = cursor.fetchone()

            cursor.execute(
                """
                UPDATE conversations
                SET updated_at = NOW()
                WHERE id = %s
                """,
                (conversation_id,),
            )

            return {
                "id": str(row[0]),
                "conversation_id": str(row[1]),
                "role": row[2],
                "content": row[3],
                "sources": row[4],
                "warnings": row[5],
                "created_at": row[6],
            }


def get_messages(conversation_id: str, user_id: str) -> list[dict]:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    m.id, m.role, m.content,
                    m.sources, m.warnings, m.created_at
                FROM messages m
                JOIN conversations c
                    ON c.id = m.conversation_id
                WHERE c.id = %s AND c.user_id = %s
                ORDER BY m.created_at ASC
                """,
                (conversation_id, user_id),
            )

            rows = cursor.fetchall()

            return [
                {
                    "id": str(row[0]),
                    "role": row[1],
                    "content": row[2],
                    "sources": row[3],
                    "warnings": row[4],
                    "created_at": row[5],
                }
                for row in rows
            ]
def delete_conversation(conversation_id: str, user_id: str) -> bool:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                DELETE FROM conversations
                WHERE id = %s AND user_id = %s
                RETURNING id
            """, (conversation_id, user_id))

            return cursor.fetchone() is not None