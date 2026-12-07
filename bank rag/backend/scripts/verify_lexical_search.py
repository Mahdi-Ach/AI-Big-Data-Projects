from datetime import UTC, datetime

from app.core.database import SessionLocal
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion, IngestionStatus
from app.retrieval.lexical_search import search_lexical_chunks


def main() -> None:
    session = SessionLocal()
    document_id = None

    try:
        document = Document(
            bank_name="Lexical Search Integration Test",
            title="Document de test lexical",
            category="integration-test",
            language="fr",
        )
        session.add(document)
        session.flush()
        document_id = document.id

        version = DocumentVersion(
            document_id=document.id,
            version_number=1,
            effective_from=datetime(2026, 1, 1, tzinfo=UTC),
            file_path="lexical-search-integration-test.pdf",
            file_hash="b" * 64,
            ingestion_status=IngestionStatus.COMPLETED,
        )
        session.add(version)
        session.flush()

        test_contents = [
            (
                "Les frais de tenue de compte sont de 2 euros. "
                "Les frais de compte sont prélevés chaque mois."
            ),
            "Les frais de tenue de compte sont de 2 euros.",
            "Les frais de carte bancaire sont de 5 euros.",
        ]

        for index, content in enumerate(test_contents):
            session.add(
                Chunk(
                    document_version_id=version.id,
                    chunk_index=index,
                    content=content,
                    page_number=index + 1,
                )
            )

        session.commit()

        results = search_lexical_chunks(
            session,
            "frais compte",
            top_k=3,
            bank_name="Lexical Search Integration Test",
            category="integration-test",
            language="fr",
            effective_at=datetime(2026, 6, 1, tzinfo=UTC),
        )

        assert len(results) == 2, f"Expected 2 results, received {len(results)}"
        assert results[0].content == test_contents[0]
        assert results[1].content == test_contents[1]
        assert results[0].rank_score > results[1].rank_score > 0

        print("\nLEXICAL SEARCH VALIDATED")
        print("-" * 50)

        for rank, result in enumerate(results, start=1):
            print(f"Rank       : {rank}")
            print(f"Content    : {result.content}")
            print(f"Rank score : {result.rank_score:.4f}")
            print(f"Page       : {result.page_number}")
            print("-" * 50)

        print("PostgreSQL full-text search ranking works correctly.")

    finally:
        session.rollback()

        if document_id is not None:
            session.query(Document).filter(Document.id == document_id).delete(
                synchronize_session=False
            )
            session.commit()
            print("\nTest document and associated records deleted.")

        session.close()


if __name__ == "__main__":
    main()
