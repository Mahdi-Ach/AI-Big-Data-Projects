
import json

from pgvector.psycopg import register_vector

from app.database.connection import get_connection
from app.database.models import Document, Chunk



def save_document(document: Document) -> None:
    with get_connection() as connection:
        register_vector(connection)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO documents (
                    document_id,
                    filename,
                    institution,
                    is_fictional,
                    source_type,
                    document_version,
                    document_status,
                    valid_from,
                    valid_until,
                    replaced_by,
                    metadata,
                    access_level,
                    allowed_roles,
                    allowed_users
                )
                VALUES (
                    %(document_id)s,
                    %(filename)s,
                    %(institution)s,
                    %(is_fictional)s,
                    %(source_type)s,
                    %(document_version)s,
                    %(document_status)s,
                    %(valid_from)s,
                    %(valid_until)s,
                    %(replaced_by)s,
                    %(metadata)s,
                    %(access_level)s,
                    %(allowed_roles)s,
                    %(allowed_users)s::uuid[]
                )
                ON CONFLICT (document_id) DO UPDATE SET
                    filename = EXCLUDED.filename,
                    institution = EXCLUDED.institution,
                    is_fictional = EXCLUDED.is_fictional,
                    source_type = EXCLUDED.source_type,
                    document_version = EXCLUDED.document_version,
                    document_status = EXCLUDED.document_status,
                    valid_from = EXCLUDED.valid_from,
                    valid_until = EXCLUDED.valid_until,
                    replaced_by = EXCLUDED.replaced_by,
                    metadata = EXCLUDED.metadata,
                    access_level = EXCLUDED.access_level,
                    allowed_roles = EXCLUDED.allowed_roles,
                    allowed_users = EXCLUDED.allowed_users
                """,
                {
                    "document_id": document.document_id,
                    "filename": document.filename,
                    "institution": document.institution,
                    "is_fictional": document.is_fictional,
                    "source_type": document.source_type,
                    "document_version": document.document_version,
                    "document_status": document.document_status,
                    "valid_from": document.valid_from,
                    "valid_until": document.valid_until,
                    "replaced_by": document.replaced_by,
                    "metadata": json.dumps(document.metadata),
                    "access_level": document.access_level,
                    "allowed_roles": document.allowed_roles or [],
                    "allowed_users": document.allowed_users or [],
                },
            )

def save_chunks(chunks: list[Chunk]) -> None:
    if not chunks:
        return

    with get_connection() as connection:
        register_vector(connection)

        with connection.cursor() as cursor:
            for chunk in chunks:
                cursor.execute(
                    """
                    INSERT INTO chunks (
                        chunk_id,
                        document_id,
                        content,
                        chunk_type,
                        page,
                        section,
                        chunk_index,
                        table_number,
                        row_index,
                        embedding,
                        metadata
                    )
                    VALUES (
                        %(chunk_id)s,
                        %(document_id)s,
                        %(content)s,
                        %(chunk_type)s,
                        %(page)s,
                        %(section)s,
                        %(chunk_index)s,
                        %(table_number)s,
                        %(row_index)s,
                        %(embedding)s,
                        %(metadata)s
                    )
                    ON CONFLICT (chunk_id) DO UPDATE SET
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding,
                        metadata = EXCLUDED.metadata
                    """,
                    {
                        "chunk_id": chunk.chunk_id,
                        "document_id": chunk.document_id,
                        "content": chunk.content,
                        "chunk_type": chunk.chunk_type,
                        "page": chunk.page,
                        "section": chunk.section,
                        "chunk_index": chunk.chunk_index,
                        "table_number": chunk.table_number,
                        "row_index": chunk.row_index,
                        "embedding": chunk.embedding,
                        "metadata": json.dumps(chunk.metadata),
                    },
                )

def list_documents() -> list[dict]:
    """
    Retourne les documents indexés avec leur nombre de chunks.
    Réservé à l'interface administrateur.
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    d.document_id,
                    d.filename,
                    d.institution,
                    d.document_version,
                    d.document_status,
                    d.is_fictional,
                    d.source_type,
                    d.valid_from,
                    d.valid_until,
                    d.replaced_by,
                    d.access_level,
                    d.allowed_roles,
                    d.allowed_users,
                    d.created_at,
                    (
                        SELECT COUNT(*)
                        FROM chunks c
                        WHERE c.document_id = d.document_id
                    ) AS chunk_count
                FROM documents d
                ORDER BY d.created_at DESC
                """
            )

            rows = cursor.fetchall()
            columns = [column.name for column in cursor.description]

            return [
                dict(zip(columns, row))
                for row in rows
            ]

def delete_document(document_id: str) -> dict | None:
    """
    Supprime un document et ses chunks de PostgreSQL.
    Retourne les informations du document supprimé.
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT document_id, filename
                FROM documents
                WHERE document_id = %s
                FOR UPDATE
                """,
                (document_id,)
            )

            row = cursor.fetchone()

            if row is None:
                return None

            deleted_document = {
                "document_id": row[0],
                "filename": row[1]
            }

            cursor.execute(
                "DELETE FROM chunks WHERE document_id = %s",
                (document_id,)
            )

            cursor.execute(
                "DELETE FROM documents WHERE document_id = %s",
                (document_id,)
            )

            return deleted_document
