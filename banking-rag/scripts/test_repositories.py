
from datetime import date

from app.database.models import Document, Chunk
from app.database.repositories import save_document, save_chunks
from app.database.connection import get_connection


def main():
    document_id = "a" * 64
    chunk_id = "b" * 64

    document = Document(
        document_id=document_id,
        filename="test_repository.pdf",
        institution="Banque Aurore",
        is_fictional=True,
        source_type="synthetic_demo",
        document_version="test",
        document_status="test",
        valid_from=date(2026, 1, 1),
        valid_until=date(2026, 12, 31),
        replaced_by=None,
        metadata={"test": True}
    )

    chunk = Chunk(
        chunk_id=chunk_id,
        document_id=document_id,
        content="Le Compte Essentiel coûte 1,50 EUR par mois.",
        chunk_type="text",
        page=1,
        section="1. Comptes",
        chunk_index=0,
        table_number=None,
        row_index=None,
        embedding=[0.0] * 384,
        metadata={"test": True}
    )

    try:
        save_document(document)
        print("Document enregistré.")

        save_chunks([chunk])
        print("Chunk enregistré.")

        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT COUNT(*) FROM documents WHERE document_id = %s",
                    (document_id,)
                )
                document_count = cursor.fetchone()[0]

                cursor.execute(
                    "SELECT COUNT(*) FROM chunks WHERE chunk_id = %s",
                    (chunk_id,)
                )
                chunk_count = cursor.fetchone()[0]

        print("Documents trouvés :", document_count)
        print("Chunks trouvés :", chunk_count)

    finally:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM documents WHERE document_id = %s",
                    (document_id,)
                )

        print("Données de test supprimées.")


if __name__ == "__main__":
    main()
