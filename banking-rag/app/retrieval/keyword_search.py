
from datetime import date

from app.database.connection import get_connection


def search_keyword_chunks(
    question: str,
    top_k: int = 5,
    document_mode: str = "all",
    reference_date: date | None = None,
    user_id: str | None = None,
    user_role: str = "USER"
) -> list[dict]:

    if document_mode not in {"current", "historical", "year", "all"}:
        raise ValueError(
            "document_mode doit être current, historical, year ou all."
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

    filter_sql = filters[document_mode]

    if document_mode == "current":
        filter_params = (reference_date, reference_date)
    elif document_mode == "year":
        filter_params = (year_end, year_start)
    else:
        filter_params = ()

    acl_sql = """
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

    acl_params = (
        user_role,
        user_role,
        user_id
    )

    with get_connection() as connection:
        with connection.cursor() as cursor:

            # 1. Recherche stricte avec AND
            cursor.execute(
                f"""
                WITH search_query AS (
                    SELECT plainto_tsquery('french', %s) AS query
                )
                SELECT
                    c.chunk_id,
                    c.document_id,
                    c.content,
                    c.chunk_type,
                    c.page,
                    c.section,
                    c.metadata,
                    d.metadata,
                    ts_rank_cd(
                        c.search_vector,
                        search_query.query
                    ) AS rank
                FROM chunks c
                JOIN documents d ON d.document_id = c.document_id
                CROSS JOIN search_query
                WHERE c.search_vector @@ search_query.query
                  AND ({filter_sql})
                  AND ({acl_sql})
                ORDER BY rank DESC
                LIMIT %s
                """,
                (
                    question,
                    *filter_params,
                    *acl_params,
                    top_k
                )
            )

            rows = cursor.fetchall()

            # 2. Recherche souple avec OR si aucun résultat strict
            if not rows:
                cursor.execute(
                    f"""
                    WITH search_query AS (
                        SELECT websearch_to_tsquery(
                            'french',
                            regexp_replace(
                                %s,
                                '[[:space:]]+',
                                ' OR ',
                                'g'
                            )
                        ) AS query
                    )
                    SELECT
                        c.chunk_id,
                        c.document_id,
                        c.content,
                        c.chunk_type,
                        c.page,
                        c.section,
                        c.metadata,
                        d.metadata,
                        ts_rank_cd(
                            c.search_vector,
                            search_query.query
                        ) AS rank
                    FROM chunks c
                    JOIN documents d ON d.document_id = c.document_id
                    CROSS JOIN search_query
                    WHERE c.search_vector @@ search_query.query
                      AND ({filter_sql})
                      AND ({acl_sql})
                    ORDER BY rank DESC
                    LIMIT %s
                    """,
                    (
                        question,
                        *filter_params,
                        *acl_params,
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
