from app.database.connection import get_connection

document_id = "2d629e3c56bc1a25bc472daa1692fecd8ef62c4b261e060b3c4f911642717453"

with get_connection() as connection:
    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT document_id, filename
            FROM documents
            WHERE document_id = %s
        """, (document_id,))

        print("DOCUMENT :", cursor.fetchall())

        cursor.execute("""
            SELECT COUNT(*)
            FROM chunks
            WHERE document_id = %s
        """, (document_id,))

        print("CHUNKS :", cursor.fetchone()[0])