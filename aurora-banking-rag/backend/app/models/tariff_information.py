
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import PricingType, TariffValidityStatus

if TYPE_CHECKING:
    from app.models.chunk import Chunk


class TariffInformation(Base):
    """Structured banking tariff extracted from a source chunk."""

    __tablename__ = "tariff_informations"
    __table_args__ = (
        Index("ix_tariff_service_key", "service_key"),
        Index("ix_tariff_validity", "validity_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chunks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    service_name: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    value_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    pricing_type: Mapped[PricingType] = mapped_column(
        Enum(
            PricingType,
            name="pricing_type",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
    )
    currency: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
    )
    components: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default="[]",
    )
    conditions: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    effective_from: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    effective_until: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )
    validity_status: Mapped[TariffValidityStatus] = mapped_column(
        Enum(
            TariffValidityStatus,
            name="tariff_validity_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=TariffValidityStatus.UNKNOWN,
        server_default=TariffValidityStatus.UNKNOWN.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    chunk: Mapped["Chunk"] = relationship(
        back_populates="tariff_informations",
    )
