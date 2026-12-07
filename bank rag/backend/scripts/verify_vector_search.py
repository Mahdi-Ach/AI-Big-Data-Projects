from datetime import UTC, datetime

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import EMBEDDING_DIMENSION, MODEL_NAME
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion, IngestionStatus
from app.retrieval.vector_search import search_similar_chunks


def make_vector(first: float, second: float = 0.0) -> list[float]:
    return [first, second] + [0.0] * (EMBEDDING_DIMENSION - 2)


def main() -> None:
    session = SessionLocal()
    document_id = None

    try:
        document = Document(
            bank_name="Vector Search Integration Test",
            title="Document de test vectoriel",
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
            file_path="vector-search-integration-test.pdf",
            file_hash="a" * 64,
            ingestion_status=IngestionStatus.COMPLETED,
        )
        session.add(version)
        session.flush()

        test_chunks = [
            (
                "Correspondance exacte avec la question.",
                make_vector(1.0),
            ),
            (
                "Correspondance proche avec la question.",
                make_vector(0.8, 0.6),
            ),
            (
                "Correspondance opposée à la question.",
                make_vector(-1.0),
            ),
        ]

        for index, (content, vector) in enumerate(test_chunks):
            chunk = Chunk(
                document_version_id=version.id,
                chunk_index=index,
                content=content,
                page_number=index + 1,
            )
            session.add(chunk)
            session.flush()

            session.add(
                ChunkEmbedding(
                    chunk_id=chunk.id,
                    embedding_model=MODEL_NAME,
                    embedding=vector,
                )
            )

        session.commit()

        query_embedding = make_vector(1.0)

        results = search_similar_chunks(
            session,
            query_embedding,
            top_k=3,
            bank_name="Vector Search Integration Test",
            category="integration-test",
            language="fr",
            effective_at=datetime(2026, 6, 1, tzinfo=UTC),
        )

        assert len(results) == 3, f"Expected 3 results, received {len(results)}"

        assert results[0].content == test_chunks[0][0]
        assert results[1].content == test_chunks[1][0]
        assert results[2].content == test_chunks[2][0]

        assert results[0].similarity_score == 1.0
        assert abs(results[1].similarity_score - 0.8) < 0.0001
        assert results[2].similarity_score == -1.0

        print("\nVECTOR SEARCH VALIDATED")
        print("-" * 50)

        for rank, result in enumerate(results, start=1):
            print(f"Rank       : {rank}")
            print(f"Content    : {result.content}")
            print(f"Distance   : {result.cosine_distance:.4f}")
            print(f"Similarity : {result.similarity_score:.4f}")
            print(f"Page       : {result.page_number}")
            print("-" * 50)

        print("PostgreSQL pgvector ranking works correctly.")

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
