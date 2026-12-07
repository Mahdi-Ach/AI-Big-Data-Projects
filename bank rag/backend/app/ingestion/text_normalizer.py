import re
import unicodedata
from dataclasses import replace

from app.ingestion.pdf_extractor import ExtractedPDF


def normalize_extracted_pdf(pdf: ExtractedPDF) -> ExtractedPDF:
    """
    Retourne une copie du PDF avec le texte normalisé page par page.

    Le résultat original n'est jamais modifié.
    """
    normalized_pages = [replace(page, text=normalize_text(page.text)) for page in pdf.pages]

    return replace(pdf, pages=normalized_pages)


def normalize_text(text: str) -> str:
    """
    Normalise le texte extrait d'un document sans détruire sa structure.

    - Préserve les accents et les caractères Unicode.
    - Convertit les espaces Unicode en espaces classiques.
    - Réduit les espaces et tabulations multiples.
    - Préserve les retours à la ligne.
    - Limite les lignes vides successives à une seule.
    """
    if not text:
        return ""

    # Normalisation Unicode : harmonise les représentations des caractères.
    text = unicodedata.normalize("NFC", text)

    # Convertit les espaces insécables et autres séparateurs Unicode.
    text = "".join(" " if unicodedata.category(char) == "Zs" else char for char in text)

    # Uniformise les fins de ligne Windows, Linux et anciennes versions de Mac.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Supprime les espaces en début et fin de chaque ligne.
    lines = [line.strip() for line in text.split("\n")]

    # Réduit les espaces et tabulations multiples à un seul espace.
    lines = [re.sub(r"[ \t]+", " ", line) for line in lines]

    # Limite les lignes vides successives à une seule.
    normalized = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))

    return normalized.strip()
