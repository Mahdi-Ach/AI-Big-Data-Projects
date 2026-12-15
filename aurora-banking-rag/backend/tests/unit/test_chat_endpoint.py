
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.main import app
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.generation import GenerationResult

client = TestClient(app)


def test_chat_endpoint_returns_answer_for_authenticated_user() -> None:
    bank_id = uuid.uuid4()

    current_user = User(
        id=uuid.uuid4(),
        bank_id=bank_id,
        email="customer@example.com",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
    )

    app.dependency_overrides[get_current_user] = lambda: current_user

    try:
        with patch(
            "app.api.v1.endpoints.chat.answer_question"
        ) as mock_answer_question:
            mock_answer_question.return_value = GenerationResult(
                answer="Les frais de tenue de compte sont gratuits.",
                model="qwen2.5:3b",
            )

            response = client.post(
                "/api/v1/chat",
                json={
                    "question": "Quels sont les frais de tenue de compte ?",
                },
            )

        assert response.status_code == 200
        assert response.json()["answer"] == (
            "Les frais de tenue de compte sont gratuits."
        )
        assert response.json()["model"] == "qwen2.5:3b"

        mock_answer_question.assert_called_once_with(
            db=mock_answer_question.call_args.kwargs["db"],
            question="Quels sont les frais de tenue de compte ?",
            bank_id=bank_id,
        )
    finally:
        app.dependency_overrides.clear()

def test_chat_endpoint_rejects_unauthenticated_user() -> None:
    app.dependency_overrides.pop(get_current_user, None)

    with patch(
        "app.api.v1.endpoints.chat.answer_question"
    ) as mock_answer_question:
        response = client.post(
            "/api/v1/chat",
            json={
                "question": "Quels sont les frais bancaires ?",
            },
        )

    assert response.status_code == 401
    mock_answer_question.assert_not_called()

def test_customer_cannot_access_admin_stats() -> None:
    bank_id = uuid.uuid4()

    current_user = User(
        id=uuid.uuid4(),
        bank_id=bank_id,
        email="customer@example.com",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
    )

    app.dependency_overrides[get_current_user] = lambda: current_user

    try:
        response = client.get("/api/v1/admin/stats")

        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_current_user, None)
