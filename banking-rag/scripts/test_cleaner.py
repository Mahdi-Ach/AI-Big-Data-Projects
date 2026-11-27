from app.ingestion.loader import load_document
from app.ingestion.extractor import extract_pdf
from app.ingestion.cleaner import clean_pages


def main():

    document_path = load_document(
        "data/raw/tarifs_particuliers_2025.pdf"
    )

    # Extraction
    extracted_pages = extract_pdf(str(document_path))

    # Cleaning
    cleaned_pages = clean_pages(extracted_pages)

    print("===== CLEANING RESULTS =====")

    for page in cleaned_pages:

        print(f"\n--- PAGE {page['page_number']} ---")

        print("\nTEXT:")
        print(page["text"])

        print(f"\nTABLES: {len(page['tables'])}")

        for table in page["tables"]:

            print(
                f"\nTable {table['table_number']} "
                f"({table['row_count']} rows, "
                f"{table['column_count']} columns)"
            )

            for row in table["data"]:
                print(row)


if __name__ == "__main__":
    main()
