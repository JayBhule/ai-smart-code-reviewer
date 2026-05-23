# backend/models/review.py
"""
Pydantic models for Code Review data.
Defines the structure of review requests, AI responses, and stored reviews.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ─── LLM Output Schema ──────────────────────────────────────────────────────

class Bug(BaseModel):
    """A detected bug in the code."""
    line: Optional[int] = None          # Line number if detectable
    description: str
    severity: str = "medium"            # high | medium | low


class Improvement(BaseModel):
    """A code improvement suggestion."""
    description: str
    example: Optional[str] = None       # Optional code example


class SecurityIssue(BaseModel):
    """A security vulnerability found in the code."""
    description: str
    cwe: Optional[str] = None           # CWE identifier e.g. "CWE-89"


class ReviewScores(BaseModel):
    """Category-based quality scores (0–10)."""
    readability: float = Field(..., ge=0, le=10)
    performance: float = Field(..., ge=0, le=10)
    security: float = Field(..., ge=0, le=10)
    maintainability: float = Field(..., ge=0, le=10)
    overall: float = Field(..., ge=0, le=10)


class AIReviewResult(BaseModel):
    """
    The structured JSON output we expect from the LLM.
    This is the core of the AI analysis.
    """
    summary: str
    bugs: list[Bug] = []
    improvements: list[Improvement] = []
    security_issues: list[SecurityIssue] = []
    scores: ReviewScores
    readability_feedback: Optional[str] = None   # Narrative readability feedback
    logic_analysis: Optional[str] = None          # Narrative logic analysis


# ─── API Request/Response Models ────────────────────────────────────────────

class ReviewRequest(BaseModel):
    """Request to analyze pasted code (not file upload)."""
    code: str = Field(..., min_length=1, max_length=100_000, description="Source code to analyze")
    language: str = Field(..., description="Programming language (python|javascript|java|cpp)")
    filename: Optional[str] = Field(None, max_length=255)

    class Config:
        # These are the only allowed language values
        json_schema_extra = {
            "example": {
                "code": "def hello():\n    print('Hello World')",
                "language": "python",
                "filename": "hello.py"
            }
        }


class GitHubAnalyzeRequest(BaseModel):
    """Request to analyze a GitHub repository."""
    repo_url: str = Field(..., description="GitHub repository URL")
    max_files: int = Field(default=10, ge=1, le=20, description="Max files to analyze")


class ReviewSummary(BaseModel):
    """Lightweight review info for list/history views."""
    id: str
    filename: Optional[str] = None
    language: str
    overall_score: float
    created_at: datetime
    summary: str


class ReviewDocument(BaseModel):
    """
    Full review document as stored in MongoDB.
    Each review is owned by a user (user_id).
    """
    id: Optional[str] = None
    user_id: str                        # Owner — checked on every data access
    filename: Optional[str] = None
    language: str
    code_snippet: str                   # First 500 chars for preview
    result: AIReviewResult
    source: str = "paste"               # "paste" | "upload" | "github"
    repo_url: Optional[str] = None      # For GitHub reviews
    created_at: datetime = Field(default_factory=datetime.utcnow)
