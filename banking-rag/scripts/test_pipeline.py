
from app.ingestion.pipeline import ingest_pdf
from app.database.connection import get_connection


PDF_PATH = "data/raw/tarifs_particuliers_2025.pdf"


def main():

    print("===== BANKING RAG - INGESTION TEST =====")

    try:
        # Lancer le pipeline complet
        result = ingest_pdf(PDF_PATH)

        print("\n===== INGESTION RESULTS =====")
        print("Document :", result["filename"])
        print("Pages :", result["pages"])
        print("Normalized items :", result["normalized_items"])
        print("Chunks :", result["chunks"])
        print("Embedding dimensions :", result["embeddings_dimensions"])
        print("Status :", result["status"])

        # Vérifier les données réellement enregistrées
        with get_connection() as connection:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM documents
                    WHERE document_id = %s
                    """,
                    (result["document_id"],)
                )

                document_count = cursor.fetchone()[0]

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM chunks
                    WHERE document_id = %s
                    """,
                    (result["document_id"],)
                )

                chunk_count = cursor.fetchone()[0]

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM chunks
                    WHERE document_id = %s
                    AND embedding IS NOT NULL
                    """,
                    (result["document_id"],)
                )

                embedded_count = cursor.fetchone()[0]

        print("\n===== DATABASE VERIFICATION =====")
        print("Documents stored :", document_count)
        print("Chunks stored :", chunk_count)
        print("Chunks with embeddings :", embedded_count)

    except Exception as error:
        print("\nINGESTION ERROR :", error)
        raise


if __name__ == "__main__":
    main()
