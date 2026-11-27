from pathlib import Path


SUPPORTED_FORMATS = {".pdf"}


def load_document(file_path: str) -> Path:
    """
    Validate a document and return its absolute path.
    """

    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    if not path.is_file():
        raise ValueError("The provided path is not a file.")

    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format: {path.suffix}. "
            f"Supported formats: {SUPPORTED_FORMATS}"
        )

    return path
