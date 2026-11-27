
from app.database.connection import get_connection


def inspect_chunks():

    query = """
        SELECT
            c.chunk_id,
            c.chunk_type,
            c.table_number,
            c.row_index,
            c.page,
            c.content,
            c.metadata
        FROM chunks c
        JOIN documents d
            ON c.document_id = d.document_id
        WHERE
            d.filename ILIKE '%tarifs_particuliers_2025%'
            AND c.page = 2
        ORDER BY
            c.table_number,
            c.row_index;
    """

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()

            for row in rows:
                print("\n" + "=" * 70)
                print("CHUNK ID :", row[0])
                print("TYPE :", row[1])
                print("TABLE :", row[2])
                print("ROW :", row[3])
                print("PAGE :", row[4])
                print("CONTENU :")
                print(row[5])
                print("METADATA :", row[6])


if __name__ == "__main__":
    inspect_chunks()
