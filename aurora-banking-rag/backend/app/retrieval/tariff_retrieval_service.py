
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.enums import TariffValidityStatus
from app.models.tariff_information import TariffInformation


def retrieve_relevant_tariffs(
    db: Session,
    bank_id: uuid.UUID,
    chunk_ids: list[uuid.UUID],
    as_of: date | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> list[TariffInformation]:
    """Retrieve confirmed tariffs valid for the requested period."""

    query = (
        db.query(TariffInformation)
        .join(Chunk, TariffInformation.chunk_id == Chunk.id)
        .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .filter(
            Document.bank_id == bank_id,
            TariffInformation.validity_status == TariffValidityStatus.CONFIRMED,
            TariffInformation.chunk_id.in_(chunk_ids),
        )
    )

    if as_of is not None:
        query = query.filter(
            TariffInformation.effective_from <= as_of,
            TariffInformation.effective_until >= as_of,
        )

    elif period_start is not None and period_end is not None:
        query = query.filter(
            TariffInformation.effective_from <= period_end,
            TariffInformation.effective_until >= period_start,
        )

    return query.order_by(
        TariffInformation.service_name,
        TariffInformation.effective_from,
    ).all()
