from app.ingestion.loader import load_document
from app.ingestion.extractor import extract_pdf


def main():
    document_path = load_document(
        "data/raw/tarifs_particuliers_2025.pdf"
    )

    pages = extract_pdf(str(document_path))

    print(f"Nombre de pages : {len(pages)}")

    for page in pages:
        print(f"\n{'=' * 50}")
        print(f"PAGE {page['page_number']}")
        print(f"{'=' * 50}")

        print("\n--- TEXTE ---")
        print(page["text"])

        print(f"\n--- TABLEAUX ({len(page['tables'])}) ---")

        for table in page["tables"]:
            print(
                f"\nTableau {table['table_number']} "
                f"({table['row_count']} lignes, "
                f"{table['column_count']} colonnes)"
            )

            for row in table["data"]:
                print(row)


if __name__ == "__main__":
    main()
