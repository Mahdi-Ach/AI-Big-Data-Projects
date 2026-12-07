from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf


@dataclass(frozen=True)
class ExtractedPage:
    """Texte extrait d'une page PDF."""

    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedPDF:
    """Résultat complet de l'extraction d'un PDF."""

    filename: str
    page_count: int
    metadata: dict[str, Any]
    pages: list[ExtractedPage]

    @property
    def has_text(self) -> bool:
        """Indique si au moins une page contient du texte exploitable."""
        return any(page.text.strip() for page in self.pages)


class PDFExtractionError(Exception):
    """Erreur rencontrée pendant l'extraction d'un PDF."""


def extract_pdf(file_path: Path) -> ExtractedPDF:
    """
    Extrait le texte d'un PDF page par page.

    Args:
        file_path: Chemin vers le fichier PDF.

    Returns:
        Métadonnées et texte extrait de chaque page.

    Raises:
        FileNotFoundError: Si le fichier n'existe pas.
        ValueError: Si le fichier n'est pas un PDF.
        PDFExtractionError: Si le PDF ne peut pas être ouvert ou lu.
    """
    if not file_path.is_file():
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if file_path.suffix.lower() != ".pdf":
        raise ValueError("The provided file must have a .pdf extension.")

    try:
        with pymupdf.open(file_path) as document:
            if document.is_encrypted:
                raise PDFExtractionError("Encrypted PDFs are not supported.")

            pages = [
                ExtractedPage(
                    page_number=page_number,
                    text=page.get_text("text").strip(),
                )
                for page_number, page in enumerate(document, start=1)
            ]

            return ExtractedPDF(
                filename=file_path.name,
                page_count=len(document),
                metadata=document.metadata or {},
                pages=pages,
            )

    except PDFExtractionError:
        raise
    except Exception as exc:
        raise PDFExtractionError(f"Failed to extract PDF: {file_path.name}") from exc
