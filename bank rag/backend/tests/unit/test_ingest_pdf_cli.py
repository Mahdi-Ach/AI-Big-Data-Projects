import hashlib
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import ingest_pdf


def test_parse_iso_date_returns_utc_datetime() -> None:
    result = ingest_pdf.parse_iso_date("2026-01-15")

    assert result == datetime(2026, 1, 15, tzinfo=UTC)
    assert result.tzinfo == UTC


def test_parse_iso_date_rejects_invalid_date() -> None:
    with pytest.raises(Exception, match="Date must use YYYY-MM-DD format"):
        ingest_pdf.parse_iso_date("2026-13-40")


def test_positive_int_accepts_positive_number() -> None:
    assert ingest_pdf.positive_int("3") == 3


@pytest.mark.parametrize("value", ["0", "-1"])
def test_positive_int_rejects_non_positive_number(value: str) -> None:
    with pytest.raises(Exception, match="Version number must be greater than zero"):
        ingest_pdf.positive_int(value)


def test_positive_int_rejects_non_integer() -> None:
    with pytest.raises(Exception, match="Version number must be an integer"):
        ingest_pdf.positive_int("abc")


def test_calculate_sha256(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.pdf"
    content = b"sample PDF content"
    file_path.write_bytes(content)

    assert ingest_pdf.calculate_sha256(file_path) == hashlib.sha256(content).hexdigest()


def test_build_parser_requires_mandatory_arguments() -> None:
    parser = ingest_pdf.build_parser()

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args([])

    assert exc_info.value.code == 2


def test_main_rejects_missing_file_before_database_access(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    missing_file = tmp_path / "missing.pdf"

    monkeypatch.setattr(
        "sys.argv",
        [
            "ingest_pdf.py",
            "--file",
            str(missing_file),
            "--bank",
            "Test Bank",
            "--title",
            "Test",
            "--category",
            "test",
            "--language",
            "fr",
            "--effective-from",
            "2026-01-01",
        ],
    )

    def fail_if_database_is_opened() -> None:
        pytest.fail("Database must not be accessed for a missing file.")

    monkeypatch.setattr(ingest_pdf, "SessionLocal", fail_if_database_is_opened)

    with pytest.raises(SystemExit) as exc_info:
        ingest_pdf.main()

    assert exc_info.value.code == 2


def test_main_detects_duplicate_without_loading_models(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pdf_path = tmp_path / "existing.pdf"
    pdf_path.write_bytes(b"existing PDF content")

    existing_version = SimpleNamespace(
        document_id="document-123",
        id="version-456",
        ingestion_status="completed",
    )

    class FakeSession:
        def __enter__(self) -> "FakeSession":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def scalar(self, statement: object) -> SimpleNamespace:
            return existing_version

    monkeypatch.setattr(ingest_pdf, "SessionLocal", FakeSession)

    def fail_if_model_loads(*args: object, **kwargs: object) -> None:
        pytest.fail("Models must not be loaded for a duplicate PDF.")

    monkeypatch.setattr(
        ingest_pdf.AutoTokenizer,
        "from_pretrained",
        fail_if_model_loads,
    )
    monkeypatch.setattr(ingest_pdf, "EmbeddingGenerator", fail_if_model_loads)

    monkeypatch.setattr(
        "sys.argv",
        [
            "ingest_pdf.py",
            "--file",
            str(pdf_path),
            "--bank",
            "Test Bank",
            "--title",
            "Test",
            "--category",
            "test",
            "--language",
            "fr",
            "--effective-from",
            "2026-01-01",
        ],
    )

    result = ingest_pdf.main()
    output = capsys.readouterr().out

    assert result == 0
    assert "DUPLICATE DETECTED" in output
    assert "document-123" in output
    assert "version-456" in output
    assert "No changes were made." in output
