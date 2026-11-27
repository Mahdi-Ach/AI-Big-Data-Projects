from app.database.connection import get_connection

query = """
SELECT
    d.filename,
    d.document_version,
    d.document_status,
    d.valid_from,
    d.valid_until,
    d.replaced_by,
    c.content
FROM documents d
JOIN chunks c ON c.document_id = d.document_id
WHERE c.content ILIKE '%Compte Essentiel%'
ORDER BY d.valid_from DESC NULLS LAST;
"""

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()

        for row in rows:
            print("\n" + "=" * 70)
            print("Fichier :", row[0])
            print("Version :", row[1])
            print("Statut :", row[2])
            print("Valide depuis :", row[3])
            print("Valide jusqu'au :", row[4])
            print("Remplacé par :", row[5])
            print("Contenu :", row[6])