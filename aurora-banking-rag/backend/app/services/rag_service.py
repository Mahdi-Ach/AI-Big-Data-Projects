
import re
import unicodedata
import uuid
from datetime import date

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, selectinload

from app.generation.generation_service import generation_service
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import DocumentStatus
from app.retrieval.date_resolver import resolve_reference_period
from app.retrieval.neighboring_chunk_service import (
    expand_neighboring_chunks,
)
from app.retrieval.retrieval_service import retrieve_relevant_chunks
from app.retrieval.tariff_retrieval_service import retrieve_relevant_tariffs
from app.schemas.generation import GenerationResult


def _normalize_text(value: str) -> str:
    """Normalize text for accent-insensitive section matching."""

    normalized = (
        unicodedata.normalize("NFKD", value.casefold())
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    return re.sub(r"\s+", " ", normalized).strip()


def _normalize_section_title(value: str) -> str:
    """Remove a numeric section prefix before matching."""

    normalized = _normalize_text(value)
    return re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", normalized)


def _question_requests_tariffs(question: str) -> bool:
    """Check whether the question explicitly requests pricing information."""

    normalized = _normalize_text(question)

    tariff_keywords = (
        "tarif",
        "prix",
        "cout",
        "combien",
        "frais",
        "cotisation",
        "montant",
        "payer",
        "payant",
        "gratu",
        "commission",
        "facture",
        "prelevement",
        "retrait",
        "virement",
        "paiement",
    )

    return any(keyword in normalized for keyword in tariff_keywords)


def _retrieve_explicitly_named_section(
    db: Session,
    question: str,
    bank_id: uuid.UUID,
    max_chunks: int,
    as_of: date | None,
    period_start: date | None,
    period_end: date | None,
) -> list[Chunk]:
    """Retrieve every chunk belonging to a section explicitly named in a question."""

    normalized_question = _normalize_text(question)

    reference_date = as_of or date.today()

    temporal_filters = (
        and_(
            DocumentVersion.effective_from <= period_end,
            (
                DocumentVersion.effective_until.is_(None)
                | (DocumentVersion.effective_until >= period_start)
            ),
        )
        if period_start is not None and period_end is not None
        else and_(
            DocumentVersion.effective_from <= reference_date,
            (
                DocumentVersion.effective_until.is_(None)
                | (DocumentVersion.effective_until >= reference_date)
            ),
        )
    )

    statement = (
        select(Chunk)
        .options(
            selectinload(Chunk.document_version).selectinload(
                DocumentVersion.document
            )
        )
        .join(
            DocumentVersion,
            Chunk.document_version_id == DocumentVersion.id,
        )
        .join(
            Document,
            DocumentVersion.document_id == Document.id,
        )
        .where(
            and_(
                Document.bank_id == bank_id,
                DocumentVersion.status == DocumentStatus.READY,
                temporal_filters,
                Chunk.metadata_["section_title"].astext.is_not(None),
            )
        )
        .order_by(
            Chunk.document_version_id,
            Chunk.chunk_index,
        )
    )

    candidates = db.scalars(statement).all()

    matching_sections: dict[tuple[uuid.UUID, str], str] = {}

    for chunk in candidates:
        section_title = (chunk.metadata_ or {}).get("section_title")

        if not isinstance(section_title, str):
            continue

        normalized_section = _normalize_section_title(section_title)

        if (
            normalized_section
            and normalized_section in normalized_question
        ):
            matching_sections[
                (chunk.document_version_id, section_title)
            ] = section_title

    if not matching_sections:
        return []

    selected: dict[uuid.UUID, Chunk] = {}

    for version_id, section_title in matching_sections:
        section_statement = (
            select(Chunk)
            .options(
                selectinload(Chunk.document_version).selectinload(
                    DocumentVersion.document
                )
            )
            .where(
                and_(
                    Chunk.document_version_id == version_id,
                    Chunk.metadata_["section_title"].astext == section_title,
                )
            )
            .order_by(Chunk.chunk_index.asc())
        )

        section_chunks = db.scalars(section_statement).all()

        for chunk in section_chunks:
            selected[chunk.id] = chunk

            if len(selected) >= max_chunks:
                return list(selected.values())

    return list(selected.values())


def answer_question(
    db: Session,
    question: str,
    bank_id: uuid.UUID,
    top_k: int = 5,
    candidate_k: int = 20,
    max_context_chunks: int = 10,
    as_of: date | None = None,
) -> GenerationResult:
    """Retrieve, expand and generate a grounded answer."""

    if max_context_chunks <= 0:
        raise ValueError("max_context_chunks must be positive.")

    reference_period = resolve_reference_period(question)

    period_start = None
    period_end = None

    if reference_period is not None and as_of is None:
        period_start, period_end = reference_period

    ranked_chunks = retrieve_relevant_chunks(
        db=db,
        query=question,
        bank_id=bank_id,
        top_k=top_k,
        candidate_k=candidate_k,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    selected_chunks = _retrieve_explicitly_named_section(
        db=db,
        question=question,
        bank_id=bank_id,
        max_chunks=max_context_chunks,
        as_of=as_of,
        period_start=period_start,
        period_end=period_end,
    )

    if not selected_chunks:
        selected_chunks = expand_neighboring_chunks(
            db=db,
            ranked_chunks=ranked_chunks,
            max_chunks=max_context_chunks,
            window_size=1,
        )

    selected_tariffs = []

    if _question_requests_tariffs(question):
        selected_tariffs = retrieve_relevant_tariffs(
            db=db,
            bank_id=bank_id,
            chunk_ids=[chunk.id for chunk in selected_chunks],
            as_of=as_of,
            period_start=period_start,
            period_end=period_end,
        )

    return generation_service.generate(
        question=question,
        chunks=selected_chunks,
        tariffs=selected_tariffs,
    )
