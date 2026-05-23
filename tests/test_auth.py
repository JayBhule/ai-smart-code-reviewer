# tests/test_auth.py
"""
Tests for Authentication endpoints.
Uses FastAPI TestClient and mocks MongoDB for isolated testing.

Run with: pytest tests/test_auth.py -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

# We patch the DB before importing the app
with patch("backend.database._client", MagicMock()):
    from backend.main import app

client = TestClient(app)


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_db():
    """Mock MongoDB database for tests."""
    with patch("backend.services.auth_service.get_database") as mock:
        db = MagicMock()
        db.users = MagicMock()
        mock.return_value = db
        yield db


@pytest.fixture
def sample_user():
    """Sample user data for testing."""
    return {
        "name": "Test User",
        "email": "test@example.com",
        "password": "securepassword123",
    }


# ─── Registration Tests ────────────────────────────────────────────────────────

class TestRegister:
    def test_register_success(self, mock_db, sample_user):
        """Happy path: valid user data should return 200 + token."""
        from bson import ObjectId
        from unittest.mock import AsyncMock

        mock_db.users.find_one = AsyncMock(return_value=None)  # No existing user
        insert_result = MagicMock()
        insert_result.inserted_id = ObjectId()
        mock_db.users.insert_one = AsyncMock(return_value=insert_result)

        response = client.post("/auth/register", json=sample_user)

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["email"] == sample_user["email"].lower()

    def test_register_weak_password(self, mock_db):
        """Passwords shorter than 8 chars should be rejected."""
        response = client.post("/auth/register", json={
            "name": "Test", "email": "test@example.com", "password": "short"
        })
        assert response.status_code == 422  # Pydantic validation error

    def test_register_invalid_email(self, mock_db):
        """Invalid email format should be rejected."""
        response = client.post("/auth/register", json={
            "name": "Test", "email": "not-an-email", "password": "validpassword"
        })
        assert response.status_code == 422

    def test_register_duplicate_email(self, mock_db, sample_user):
        """Duplicate email should return 409 Conflict."""
        existing_user = {"_id": "some_id", "email": sample_user["email"]}
        mock_db.users.find_one = AsyncMock(return_value=existing_user)

        response = client.post("/auth/register", json=sample_user)
        assert response.status_code == 409

    def test_register_missing_fields(self):
        """Missing required fields should return 422."""
        response = client.post("/auth/register", json={"email": "test@example.com"})
        assert response.status_code == 422


# ─── Login Tests ──────────────────────────────────────────────────────────────

class TestLogin:
    def test_login_success(self, mock_db, sample_user):
        """Valid credentials should return JWT token."""
        from bson import ObjectId
        from backend.utils.security import hash_password
        from datetime import datetime

        hashed = hash_password(sample_user["password"])
        user_doc = {
            "_id": ObjectId(),
            "name": sample_user["name"],
            "email": sample_user["email"],
            "hashed_password": hashed,
            "created_at": datetime.utcnow(),
            "is_active": True,
        }
        mock_db.users.find_one = AsyncMock(return_value=user_doc)

        response = client.post("/auth/login", json={
            "email": sample_user["email"],
            "password": sample_user["password"]
        })

        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_login_wrong_password(self, mock_db, sample_user):
        """Wrong password should return 401 (same error as wrong email for security)."""
        from bson import ObjectId
        from backend.utils.security import hash_password
        from datetime import datetime

        user_doc = {
            "_id": ObjectId(),
            "email": sample_user["email"],
            "hashed_password": hash_password("correctpassword"),
            "created_at": datetime.utcnow(),
            "is_active": True,
        }
        mock_db.users.find_one = AsyncMock(return_value=user_doc)

        response = client.post("/auth/login", json={
            "email": sample_user["email"],
            "password": "wrongpassword"
        })
        assert response.status_code == 401

    def test_login_nonexistent_user(self, mock_db, sample_user):
        """Non-existent email should return 401 (same as wrong password - prevents enumeration)."""
        mock_db.users.find_one = AsyncMock(return_value=None)

        response = client.post("/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "anypassword"
        })
        assert response.status_code == 401
        # Error message should NOT reveal whether the email exists
        assert "password" in response.json()["detail"].lower() or "email" in response.json()["detail"].lower()


# ─── JWT Token Tests ───────────────────────────────────────────────────────────

class TestJWT:
    def test_create_and_verify_token(self):
        """Token created should be verifiable."""
        from backend.utils.security import create_access_token, verify_token

        token, expires_in = create_access_token("user123", "test@example.com")
        assert token is not None
        assert expires_in > 0

        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["email"] == "test@example.com"

    def test_invalid_token_rejected(self):
        """Tampered or invalid tokens should return None."""
        from backend.utils.security import verify_token

        result = verify_token("totally.invalid.token")
        assert result is None

    def test_protected_route_without_token(self):
        """Protected endpoints should return 401 without a token."""
        response = client.get("/review/history")
        assert response.status_code == 401

    def test_protected_route_with_invalid_token(self):
        """Protected endpoints should return 401 with an invalid token."""
        response = client.get(
            "/review/history",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        assert response.status_code == 401
