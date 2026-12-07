from fastapi.testclient import TestClient

from app.api.v1.chat import get_chat_service
from app.main import app
from app.schemas.chat import ChatResponse

client = TestClient(app)


class FakeChatService:
    def ask(self, request):
        return ChatResponse(
            answer=f"Question re?ue : {request.question}",
            abstained=False,
            citations=[],
            retrieval_count=3,
        )


def test_chat_endpoint_returns_answer() -> None:
    app.dependency_overrides[get_chat_service] = FakeChatService

    try:
        response = client.post(
            "/api/v1/chat",
            json={"question": "  Quel est le tarif ?  "},
        )
    finally:
        app.dependency_overrides.pop(get_chat_service, None)

    assert response.status_code == 200
    assert response.json()["answer"] == "Question re?ue : Quel est le tarif ?"
    assert response.json()["abstained"] is False
    assert response.json()["retrieval_count"] == 3
    assert response.json()["citations"] == []


def test_chat_endpoint_rejects_empty_question() -> None:
    response = client.post(
        "/api/v1/chat",
        json={"question": "   "},
    )

    assert response.status_code == 422


def test_chat_endpoint_rejects_candidate_k_below_top_k() -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "question": "Quel est le tarif ?",
            "top_k": 5,
            "candidate_k": 3,
        },
    )

    assert response.status_code == 422


def test_chat_endpoint_rejects_naive_effective_at() -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "question": "Quel ?tait le tarif ?",
            "effective_at": "2025-01-01T10:00:00",
        },
    )

    assert response.status_code == 422


def test_chat_endpoint_rejects_unknown_fields() -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "question": "Quel est le tarif ?",
            "unknown": "value",
        },
    )

    assert response.status_code == 422
