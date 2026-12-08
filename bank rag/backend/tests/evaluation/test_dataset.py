import json
from pathlib import Path
from uuid import UUID

DATASET_PATH = Path(__file__).parent / "datasets" / "bnp_paribas_tariffs_2026.json"


def load_dataset() -> dict:
    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_dataset_contains_twenty_questions():
    dataset = load_dataset()
    assert len(dataset["questions"]) == 20


def test_question_ids_are_unique():
    questions = load_dataset()["questions"]
    ids = [question["id"] for question in questions]
    assert len(ids) == len(set(ids))


def test_all_questions_have_required_fields():
    required_fields = {
        "id",
        "question",
        "expected_answer",
        "relevant_chunk_ids",
        "expected_pages",
        "answerable",
    }

    for question in load_dataset()["questions"]:
        assert required_fields.issubset(question)
        assert question["id"]
        assert question["question"].strip()
        assert isinstance(question["answerable"], bool)
        assert isinstance(question["relevant_chunk_ids"], list)
        assert isinstance(question["expected_pages"], list)


def test_answerable_questions_have_reference_answers_and_chunks():
    for question in load_dataset()["questions"]:
        if question["answerable"]:
            assert question["expected_answer"]
            assert question["relevant_chunk_ids"]
            assert question["expected_pages"]


def test_unanswerable_questions_have_no_reference_chunks():
    for question in load_dataset()["questions"]:
        if not question["answerable"]:
            assert question["expected_answer"] is None
            assert question["relevant_chunk_ids"] == []
            assert question["expected_pages"] == []


def test_chunk_ids_are_valid_uuids():
    for question in load_dataset()["questions"]:
        for chunk_id in question["relevant_chunk_ids"]:
            UUID(chunk_id)


def test_dataset_targets_expected_bnp_document():
    dataset = load_dataset()
    assert dataset["document_id"] == ("44b414d9-791c-444e-af1c-b344b1240dbf")
    assert dataset["version_id"] == ("a168bc27-2c10-407d-94bf-f361f4ac62d8")
    assert dataset["bank_name"] == "BNP Paribas"
    assert dataset["effective_from"] == "2026-01-01"
