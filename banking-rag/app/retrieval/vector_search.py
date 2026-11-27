
from datetime import date

from pgvector.psycopg import register_vector

from app.database.connection import get_connection


def search_similar_chunks(
    query_embedding,
    top_k: int = 5,
    document_mode: str = "all",
    reference_date: date | None = None,
    user_id: str | None = None,
    user_role: str = "USER"
) -> list[dict]:

    if document_mode not in {"current", "historical", "year", "all"}:
        raise ValueError(
            "document_mode doit être current, historical ou all"
        )

    if user_role not in {"USER", "ADMIN"}:
        raise ValueError("Rôle utilisateur invalide")

    reference_date = reference_date or date.today()

    if document_mode == "year":
        year_start = date(reference_date.year, 1, 1)
        year_end = date(reference_date.year, 12, 31)

    filters = {
        "current": """
            d.document_status = 'active'
            AND (d.valid_from IS NULL OR d.valid_from <= %s)
            AND (d.valid_until IS NULL OR d.valid_until >= %s)
        """,
        "historical": """
            d.document_status IN ('expired', 'archived', 'superseded')
        """,
        "year": """
            (d.valid_from IS NULL OR d.valid_from <= %s)
            AND (d.valid_until IS NULL OR d.valid_until >= %s)
        """,
        "all": "TRUE"
    }

    acl_filter = """
        (
            %s = 'ADMIN'
            OR d.access_level = 'PUBLIC'
            OR (
                d.access_level = 'ROLE'
                AND %s = ANY(d.allowed_roles)
            )
            OR (
                d.access_level = 'PRIVATE'
                AND %s::uuid = ANY(d.allowed_users)
            )
        )
    """

    with get_connection() as connection:
        register_vector(connection)

        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT
                    c.chunk_id,
                    c.document_id,
                    c.content,
                    c.chunk_type,
                    c.page,
                    c.section,
                    c.metadata,
                    d.metadata,
                    1 - (c.embedding <=> %s) AS similarity

                FROM chunks c

                JOIN documents d
                    ON d.document_id = c.document_id

                WHERE
                    c.embedding IS NOT NULL
                    AND ({filters[document_mode]})
                    AND ({acl_filter})

                ORDER BY c.embedding <=> %s
                LIMIT %s
                """,
                (
                    query_embedding,
                    *(
                        (reference_date, reference_date)
                        if document_mode == "current"
                        else (
                            (year_end, year_start)
                            if document_mode == "year"
                            else ()
                        )
                    ),
                    user_role,
                    user_role,
                    user_id,
                    query_embedding,
                    top_k
                )
            )

            rows = cursor.fetchall()

    return [
        {
            "chunk_id": row[0],
            "document_id": row[1],
            "content": row[2],
            "chunk_type": row[3],
            "page": row[4],
            "section": row[5],
            "metadata": {
                **(row[6] or {}),
                **(row[7] or {})
            },
            "score": float(row[8])
        }
        for row in rows
    ]
