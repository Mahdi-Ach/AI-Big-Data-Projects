from enum import StrEnum


class UserRole(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"


class DocumentStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class ContentType(StrEnum):
    TEXT = "text"
    TABLE = "table"
    QA = "qa"
class PricingType(StrEnum):
    FIXED = "fixed"
    PERCENTAGE = "percentage"
    FREE = "free"
    CONDITIONAL = "conditional"
    OTHER = "other"


class TariffValidityStatus(StrEnum):
    CONFIRMED = "confirmed"
    UNKNOWN = "unknown"
    SUPERSEDED = "superseded"
