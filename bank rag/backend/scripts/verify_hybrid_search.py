from datetime import UTC, datetime

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import EMBEDDING_DIMENSION, MODEL_NAME
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document import Document
from app.models.document_version import DocumentVersion, IngestionStatus
from app.retrieval.hybrid_search import search_hybrid_chunks


def make_vector(first: float, second: float = 0.0) -> list[float]:
    return [first, second] + [0.0] * (EMBEDDING_DIMENSION - 2)


def main() -> None:
    session = SessionLocal()
    document_id = None

    try:
        document = Document(
            bank_name="Hybrid Search Integration Test",
            title="Document de test hybride",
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
            file_path="hybrid-search-integration-test.pdf",
            file_hash="c" * 64,
            ingestion_status=IngestionStatus.COMPLETED,
        )
        session.add(version)
        session.flush()

        test_chunks = [
            (
                "Les frais de compte sont de 2 euros. "
                "Les frais de compte sont preleves chaque mois.",
                make_vector(0.8, 0.6),
            ),
            (
                "Informations sur les cartes bancaires et paiements.",
                make_vector(1.0),
            ),
            (
                "Les frais de tenue de compte sont de 2 euros.",
                make_vector(-1.0),
            ),
        ]

        chunk_ids = {}

        for index, (content, vector) in enumerate(test_chunks):
            chunk = Chunk(
                document_version_id=version.id,
                chunk_index=index,
                content=content,
                page_number=index + 1,
            )
            session.add(chunk)
            session.flush()

            chunk_ids[content] = chunk.id

            session.add(
                ChunkEmbedding(
                    chunk_id=chunk.id,
                    embedding_model=MODEL_NAME,
                    embedding=vector,
                )
            )

        session.commit()

        results = search_hybrid_chunks(
            session,
            query="frais compte",
            query_embedding=make_vector(1.0),
            top_k=3,
            candidate_k=3,
            rrf_k=60,
            bank_name="Hybrid Search Integration Test",
            category="integration-test",
            language="fr",
            effective_at=datetime(2026, 6, 1, tzinfo=UTC),
        )

        assert len(results) == 3, f"Expected 3 results, received {len(results)}"

        # The lexical first result must win the fusion.
        assert results[0].chunk_id == chunk_ids[test_chunks[0][0]]
        assert results[1].chunk_id == chunk_ids[test_chunks[2][0]]
        assert results[2].chunk_id == chunk_ids[test_chunks[1][0]]

        # Verify individual rankings from both search engines.
        by_id = {result.chunk_id: result for result in results}

        lexical_first = by_id[chunk_ids[test_chunks[0][0]]]
        vector_first = by_id[chunk_ids[test_chunks[1][0]]]
        lexical_second = by_id[chunk_ids[test_chunks[2][0]]]

        assert lexical_first.lexical_rank == 1
        assert lexical_first.vector_rank == 2

        assert vector_first.vector_rank == 1
        assert vector_first.lexical_rank is None

        assert lexical_second.lexical_rank == 2
        assert lexical_second.vector_rank == 3

        assert lexical_first.rrf_score > lexical_second.rrf_score > vector_first.rrf_score

        print("\nHYBRID SEARCH VALIDATED")
        print("=" * 60)

        for rank, result in enumerate(results, start=1):
            print(f"Fusion rank      : {rank}")
            print(f"Content          : {result.content}")
            print(f"RRF score        : {result.rrf_score:.6f}")
            print(f"Vector rank      : {result.vector_rank}")
            print(f"Lexical rank     : {result.lexical_rank}")
            print(f"Vector similarity: {result.similarity_score}")
            print(f"Lexical score    : {result.lexical_score}")
            print("-" * 60)

        print("Vector and lexical rankings were successfully fused.")
        print("RRF ranking and individual engine ranks are correct.")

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
