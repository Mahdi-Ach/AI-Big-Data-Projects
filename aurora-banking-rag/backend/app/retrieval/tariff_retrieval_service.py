import uuid
from datetime import date

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import DocumentStatus, TariffValidityStatus
from app.models.tariff_information import TariffInformation


def retrieve_relevant_tariffs(
    db: Session,
    bank_id: uuid.UUID,
    as_of: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[TariffInformation]:
    """Retrieve confirmed tariffs from ready document versions."""

    query = (
        db.query(TariffInformation)
        .join(Chunk, TariffInformation.chunk_id == Chunk.id)
        .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .filter(
            Document.bank_id == bank_id,
            DocumentVersion.status == DocumentStatus.READY,
            TariffInformation.validity_status == TariffValidityStatus.CONFIRMED,
        )
    )

    if as_of is not None:
        query = query.filter(
            or_(
                TariffInformation.effective_from.is_(None),
                TariffInformation.effective_from <= as_of,
            ),
            or_(
                TariffInformation.effective_until.is_(None),
                TariffInformation.effective_until >= as_of,
            ),
            DocumentVersion.effective_from <= as_of,
            or_(
                DocumentVersion.effective_until.is_(None),
                DocumentVersion.effective_until >= as_of,
            ),
        )

    elif period_start is not None and period_end is not None:
        query = query.filter(
            or_(
                TariffInformation.effective_from.is_(None),
                TariffInformation.effective_from <= period_end,
            ),
            or_(
                TariffInformation.effective_until.is_(None),
                TariffInformation.effective_until >= period_start,
            ),
            DocumentVersion.effective_from <= period_end,
            or_(
                DocumentVersion.effective_until.is_(None),
                DocumentVersion.effective_until >= period_start,
            ),
        )

    return query.order_by(
        TariffInformation.service_name,
        TariffInformation.effective_from,
    ).all()
