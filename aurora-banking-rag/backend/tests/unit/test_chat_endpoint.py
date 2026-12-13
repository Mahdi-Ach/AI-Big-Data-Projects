
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.generation import GenerationResult

client = TestClient(app)


@patch("app.api.v1.endpoints.chat.answer_question")
def test_chat_endpoint_returns_answer(mock_answer_question) -> None:
    bank_id = uuid.uuid4()

    mock_answer_question.return_value = GenerationResult(
        answer="Les frais de tenue de compte sont gratuits.",
        model="qwen2.5:3b",
    )

    response = client.post(
        "/api/v1/chat",
        json={
            "question": "Quels sont les frais de tenue de compte ?",
            "bank_id": str(bank_id),
        },
    )

    assert response.status_code == 200
    assert response.json()["answer"] == (
        "Les frais de tenue de compte sont gratuits."
    )
    assert response.json()["model"] == "qwen2.5:3b"

    mock_answer_question.assert_called_once()
