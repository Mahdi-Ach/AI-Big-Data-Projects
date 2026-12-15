from pathlib import Path
from typing import cast

from transformers import AutoTokenizer

from app.core.config import settings
from app.ingestion.chunker import DocumentChunker, TokenizerProtocol
from app.ingestion.pdf_extractor import extract_pdf
from app.ingestion.structure_detector import detect_page_structure
from app.ingestion.tariff_extractor import TariffExtractor

PROJECT_ROOT = Path(__file__).resolve().parents[2]
pdf_path = PROJECT_ROOT / "data" / "raw" / "tarifs_particuliers_2025.pdf"

tokenizer = cast(
    TokenizerProtocol,
    AutoTokenizer.from_pretrained(settings.embedding_model),
)
extractor = TariffExtractor()
chunker = DocumentChunker(tokenizer=tokenizer)

pages = extract_pdf(pdf_path)
elements = [
    element
    for page in pages
    for element in detect_page_structure(page)
]
chunks = chunker.chunk_elements(elements)

total = 0

for chunk in chunks:
    tariff_effective_from, tariff_effective_until = (
        extractor.extract_validity_period(
            "\n".join(
                block.text
                for page in pages
                for block in page.text_blocks
            )
        )
    )

    tariffs = extractor.extract(
        chunk,
        effective_from=tariff_effective_from,
        effective_until=tariff_effective_until,
    )

    if not tariffs:
        continue

    print(f"\nPage {chunk.page_number} | Chunk {chunk.chunk_index}")

    for tariff in tariffs:
        total += 1
        print(
            f"- {tariff.service_name}: {tariff.value_text}\n"
            f"  Type: {tariff.pricing_type.value}\n"
            f"  Amount: {tariff.amount}\n"
            f"  Currency: {tariff.currency}\n"
            f"  Components: {tariff.components}\n"
            f"  Conditions: {tariff.conditions}\n"
            f"  Effective from: {tariff.effective_from}\n"
            f"  Effective until: {tariff.effective_until}\n"
            f"  Validity: {tariff.validity_status.value}"
        )

print(f"\nTotal extracted tariffs: {total}")
