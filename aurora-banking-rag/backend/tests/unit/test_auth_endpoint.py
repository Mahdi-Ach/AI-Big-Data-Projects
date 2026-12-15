import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.main import app
from app.models.enums import UserRole
from app.models.user import User

client = TestClient(app)


def test_get_me_returns_authenticated_user() -> None:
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
        response = client.get("/api/v1/auth/me")

        assert response.status_code == 200
        assert response.json()["email"] == "customer@example.com"
        assert response.json()["role"] == "customer"
        assert response.json()["bank_id"] == str(bank_id)
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_get_me_rejects_unauthenticated_user() -> None:
    app.dependency_overrides.pop(get_current_user, None)

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401

@patch("app.api.dependencies.decode_access_token")
def test_get_me_accepts_authentication_cookie(mock_decode_access_token) -> None:
    from app.db.session import get_db

    user_id = uuid.uuid4()
    bank_id = uuid.uuid4()

    user = User(
        id=user_id,
        bank_id=bank_id,
        email="customer@example.com",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
    )

    mock_decode_access_token.return_value = user_id

    class FakeDB:
        def scalar(self, query):
            return user

    app.dependency_overrides[get_db] = lambda: FakeDB()

    try:
        response = client.get(
            "/api/v1/auth/me",
            cookies={"access_token": "valid-test-token"},
        )

        assert response.status_code == 200
        assert response.json()["email"] == "customer@example.com"
        mock_decode_access_token.assert_called_once_with("valid-test-token")
    finally:
        app.dependency_overrides.pop(get_db, None)


@patch("app.api.v1.endpoints.auth.create_access_token")
@patch("app.api.v1.endpoints.auth.verify_password")
def test_customer_can_login(
    mock_verify_password,
    mock_create_access_token,
) -> None:
    from app.db.session import get_db

    bank_id = uuid.uuid4()
    user = User(
        id=uuid.uuid4(),
        bank_id=bank_id,
        email="customer@example.com",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
        password_hash="hashed_password",
    )

    mock_verify_password.return_value = True
    mock_create_access_token.return_value = "test-token"

    class FakeDB:
        def scalar(self, query):
            return user

    app.dependency_overrides[get_db] = lambda: FakeDB()

    try:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "customer@example.com",
                "password": "correct-password",
            },
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Authentication successful"
        assert response.cookies.get("access_token") == "test-token"
        assert "httponly" in response.headers["set-cookie"].lower()
        mock_verify_password.assert_called_once_with(
            "correct-password",
            "hashed_password",
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

@patch("app.api.v1.endpoints.auth.verify_password")
def test_login_rejects_invalid_password(mock_verify_password) -> None:
    from app.db.session import get_db

    user = User(
        id=uuid.uuid4(),
        bank_id=uuid.uuid4(),
        email="customer@example.com",
        full_name="Test Customer",
        role=UserRole.CUSTOMER,
        password_hash="hashed_password",
    )

    mock_verify_password.return_value = False

    class FakeDB:
        def scalar(self, query):
            return user

    app.dependency_overrides[get_db] = lambda: FakeDB()

    try:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "customer@example.com",
                "password": "wrong-password",
            },
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"
    finally:
        app.dependency_overrides.pop(get_db, None)
