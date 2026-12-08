import argparse
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from sqlalchemy import func, select
from transformers import AutoTokenizer

from app.core.database import SessionLocal
from app.embeddings.embedding_generator import MODEL_NAME, EmbeddingGenerator
from app.ingestion.chunker import TokenizerProtocol
from app.models.chunk import Chunk
from app.models.chunk_embedding import ChunkEmbedding
from app.models.document_version import DocumentVersion
from app.services.ingestion_service import IngestionService


def parse_iso_date(value: str) -> datetime:
    try:
        return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=UTC)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Date must use YYYY-MM-DD format.") from exc


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Version number must be an integer.") from exc

    if number <= 0:
        raise argparse.ArgumentTypeError("Version number must be greater than zero.")

    return number


def calculate_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest a PDF document into the Banking RAG database."
    )

    parser.add_argument("--file", required=True, help="Path to the PDF file.")
    parser.add_argument("--bank", required=True, help="Bank or organization name.")
    parser.add_argument("--title", required=True, help="Document title.")
    parser.add_argument("--category", required=True, help="Document category.")
    parser.add_argument("--language", required=True, help="Document language code.")

    parser.add_argument(
        "--effective-from",
        required=True,
        type=parse_iso_date,
        help="Effective start date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--effective-until",
        type=parse_iso_date,
        help="Effective end date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--published-at",
        type=parse_iso_date,
        help="Publication date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--version-number",
        type=positive_int,
        default=1,
        help="Document version number (default: 1).",
    )
    parser.add_argument(
        "--source-url",
        help="Original document URL.",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    pdf_path = Path(args.file).expanduser().resolve()

    if not pdf_path.is_file():
        parser.error(f"PDF file does not exist: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        parser.error("The input file must have a .pdf extension.")

    if pdf_path.stat().st_size == 0:
        parser.error("The PDF file is empty.")

    if args.effective_until is not None and args.effective_until <= args.effective_from:
        parser.error("--effective-until must be after --effective-from.")

    file_hash = calculate_sha256(pdf_path)

    print("\n========== PDF INFORMATION ==========")
    print(f"File       : {pdf_path.name}")
    print(f"Size       : {pdf_path.stat().st_size:,} bytes")
    print(f"SHA-256    : {file_hash}")
    print(f"Bank       : {args.bank}")
    print(f"Title      : {args.title}")
    print(f"Category   : {args.category}")
    print(f"Language   : {args.language}")
    print(f"Version    : {args.version_number}")

    with SessionLocal() as db:
        existing = db.scalar(select(DocumentVersion).where(DocumentVersion.file_hash == file_hash))

        if existing is not None:
            print("\n========== DUPLICATE DETECTED ==========")
            print("This PDF already exists in the database.")
            print(f"Document ID : {existing.document_id}")
            print(f"Version ID  : {existing.id}")
            print(f"Status      : {existing.ingestion_status}")
            print("No changes were made.")
            return 0

        print("\n========== LOADING MODELS ==========")
        tokenizer = cast(
            TokenizerProtocol,
            AutoTokenizer.from_pretrained(MODEL_NAME),
        )
        embedding_generator = EmbeddingGenerator(device="cpu")

        service = IngestionService(
            db=db,
            tokenizer=tokenizer,
            embedding_generator=embedding_generator,
        )

        print("\n========== INGESTION ==========")

        result = service.ingest_pdf(
            pdf_path,
            bank_name=args.bank,
            title=args.title,
            category=args.category,
            language=args.language,
            effective_from=args.effective_from,
            effective_until=args.effective_until,
            published_at=args.published_at,
            version_number=args.version_number,
            source_url=args.source_url,
            metadata={"original_filename": pdf_path.name},
        )

        chunk_count = db.scalar(
            select(func.count())
            .select_from(Chunk)
            .where(Chunk.document_version_id == result.version_id)
        )

        embedding_count = db.scalar(
            select(func.count())
            .select_from(ChunkEmbedding)
            .join(Chunk, ChunkEmbedding.chunk_id == Chunk.id)
            .where(Chunk.document_version_id == result.version_id)
        )

        first_embedding = db.scalar(
            select(ChunkEmbedding)
            .join(Chunk, ChunkEmbedding.chunk_id == Chunk.id)
            .where(Chunk.document_version_id == result.version_id)
            .limit(1)
        )

        if chunk_count != result.chunk_count:
            raise RuntimeError("Stored chunk count does not match ingestion result.")

        if embedding_count != result.embedding_count:
            raise RuntimeError("Stored embedding count does not match ingestion result.")

        if first_embedding is None or len(first_embedding.embedding) != 384:
            raise RuntimeError("Embedding validation failed.")

        print("\n========== INGESTION SUCCESS ==========")
        print(f"Document ID : {result.document_id}")
        print(f"Version ID  : {result.version_id}")
        print(f"Chunks      : {chunk_count}")
        print(f"Embeddings  : {embedding_count}")
        print(f"Dimension   : {len(first_embedding.embedding)}")
        print(f"SHA-256     : {result.file_hash}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
