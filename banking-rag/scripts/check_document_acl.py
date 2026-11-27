from app.database.connection import get_connection

with get_connection() as connection:
    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT
                current_database(),
                current_schema(),
                current_user
        """)

        print("DATABASE :", cursor.fetchone())

        cursor.execute("""
            SELECT COUNT(*)
            FROM documents
        """)
        print("DOCUMENTS :", cursor.fetchone()[0])

        cursor.execute("""
            SELECT COUNT(*)
            FROM chunks
        """)
        print("CHUNKS :", cursor.fetchone()[0])

        cursor.execute("""
            SELECT
                c.document_id,
                COUNT(*) AS chunk_count
            FROM chunks c
            LEFT JOIN documents d
                ON d.document_id = c.document_id
            WHERE d.document_id IS NULL
            GROUP BY c.document_id
        """)

        print("\nCHUNKS SANS DOCUMENT :")

        for row in cursor.fetchall():
            print(row)

        cursor.execute("""
            SELECT
                document_id,
                filename,
                document_status,
                metadata
            FROM documents
        """)

        print("\nDOCUMENTS ENREGISTRÉS :")

        for row in cursor.fetchall():
            print(row)