# tests/test_review.py
"""
Tests for Code Review endpoints.
Uses FastAPI TestClient with mocked AI and MongoDB.

Run with: pytest tests/test_review.py -v
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

SAMPLE_CODE = """
def hello(name):
    print("Hello " + name)
    return name
"""

MOCK_REVIEW_RESULT = {
    "summary": "Simple greeting function. Good for basic use.",
    "readability_feedback": "Clear and readable. Could add type hints.",
    "logic_analysis": "Logic is straightforward with no issues.",
    "bugs": [],
    "improvements": [
        {"description": "Add type hints for better readability.", "example": "def hello(name: str) -> str:"}
    ],
    "security_issues": [],
    "scores": {
        "readability": 7.5,
        "performance": 8.0,
        "security": 9.0,
        "maintainability": 7.0,
        "overall": 7.9,
    }
}


@pytest.fixture
def auth_headers():
    """Create a valid auth token for tests."""
    from backend.utils.security import create_access_token
    token, _ = create_access_token("test_user_id", "test@example.com")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_db():
    with patch("backend.services.auth_service.get_database") as auth_db, \
         patch("backend.services.review_service.get_database") as review_db:
        from bson import ObjectId
        from datetime import datetime

        # Mock user for auth
        db_auth = MagicMock()
        user_doc = {
            "_id": ObjectId("6642a1b2c3d4e5f6a7b8c9d0"),
            "name": "Test User",
            "email": "test@example.com",
            "hashed_password": "hashed",
            "created_at": datetime.utcnow(),
            "is_active": True,
        }
        db_auth.users.find_one = AsyncMock(return_value=user_doc)
        auth_db.return_value = db_auth

        # Mock reviews collection
        db_review = MagicMock()
        db_review.reviews.insert_one = AsyncMock(return_value=MagicMock(inserted_id=ObjectId()))
        db_review.reviews.find_one = AsyncMock(return_value=None)
        review_db.return_value = db_review

        yield db_auth, db_review


@pytest.fixture
def mock_ai():
    """Mock the AI service so tests don't make real API calls."""
    from backend.models.review import AIReviewResult, ReviewScores

    mock_result = AIReviewResult(
        summary=MOCK_REVIEW_RESULT["summary"],
        readability_feedback=MOCK_REVIEW_RESULT["readability_feedback"],
        logic_analysis=MOCK_REVIEW_RESULT["logic_analysis"],
        bugs=[],
        improvements=[],
        security_issues=[],
        scores=ReviewScores(**MOCK_REVIEW_RESULT["scores"]),
    )

    with patch("backend.services.review_service.analyze_code", new_callable=AsyncMock) as mock:
        mock.return_value = mock_result
        yield mock


with patch("backend.database._client", MagicMock()):
    from backend.main import app

client = TestClient(app)


class TestPasteReview:
    def test_analyze_paste_success(self, auth_headers, mock_db, mock_ai):
        """Valid pasted code should return 200 with AI review."""
        response = client.post(
            "/review/analyze/paste",
            json={"code": SAMPLE_CODE, "language": "python"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "result" in data
        assert "scores" in data["result"]
        assert "summary" in data["result"]

    def test_analyze_paste_empty_code(self, auth_headers):
        """Empty code should return 422."""
        response = client.post(
            "/review/analyze/paste",
            json={"code": "", "language": "python"},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_analyze_paste_requires_auth(self):
        """Unauthenticated request should return 401."""
        response = client.post(
            "/review/analyze/paste",
            json={"code": SAMPLE_CODE, "language": "python"},
        )
        assert response.status_code == 401

    def test_analyze_paste_all_languages(self, auth_headers, mock_db, mock_ai):
        """All four supported languages should work."""
        for lang in ["python", "javascript", "java", "cpp"]:
            response = client.post(
                "/review/analyze/paste",
                json={"code": SAMPLE_CODE, "language": lang},
                headers=auth_headers,
            )
            assert response.status_code == 200, f"Failed for language: {lang}"


class TestFileUpload:
    def test_upload_valid_python_file(self, auth_headers, mock_db, mock_ai):
        """Valid .py file upload should return 200."""
        response = client.post(
            "/review/analyze/upload",
            headers=auth_headers,
            files={"file": ("test.py", SAMPLE_CODE.encode(), "text/plain")},
        )
        assert response.status_code == 200

    def test_upload_invalid_extension(self, auth_headers):
        """Non-allowed file extension should return 400."""
        response = client.post(
            "/review/analyze/upload",
            headers=auth_headers,
            files={"file": ("malware.exe", b"bad content", "application/octet-stream")},
        )
        assert response.status_code == 400

    def test_upload_requires_auth(self):
        """Unauthenticated upload should return 401."""
        response = client.post(
            "/review/analyze/upload",
            files={"file": ("test.py", SAMPLE_CODE.encode(), "text/plain")},
        )
        assert response.status_code == 401

    def test_upload_too_large(self, auth_headers):
        """File over 1 MB should return 413."""
        large_content = b"x" * (1024 * 1024 + 1)  # Just over 1 MB
        response = client.post(
            "/review/analyze/upload",
            headers=auth_headers,
            files={"file": ("big.py", large_content, "text/plain")},
        )
        assert response.status_code == 413


class TestReviewHistory:
    def test_history_requires_auth(self):
        """History endpoint requires authentication."""
        response = client.get("/review/history")
        assert response.status_code == 401

    def test_get_review_by_id_not_found(self, auth_headers, mock_db):
        """Non-existent review ID should return 404."""
        _, db_review = mock_db
        db_review.find_one = AsyncMock(return_value=None)

        response = client.get(
            "/review/nonexistentid123",
            headers=auth_headers,
        )
        assert response.status_code == 404
