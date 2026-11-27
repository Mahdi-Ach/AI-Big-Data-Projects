
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass
class Document:
    document_id: str
    filename: str
    institution: str
    is_fictional: bool
    source_type: str
    document_version: str
    document_status: str
    valid_from: date | None
    valid_until: date | None
    replaced_by: str | None
    metadata: dict[str, Any]
    access_level: str = "PUBLIC"
    allowed_roles: list[str] | None = None
    allowed_users: list[str] | None = None

@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    content: str
    chunk_type: str
    page: int
    section: str | None
    chunk_index: int | None
    table_number: int | None
    row_index: int | None
    embedding: list[float]
    metadata: dict[str, Any]
