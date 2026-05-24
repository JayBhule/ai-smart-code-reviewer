# backend/routes/github_analyzer.py
"""
GitHub Repository Analyzer Routes.
Fetches files from a GitHub repo and runs AI review on each.
"""

from fastapi import APIRouter, Depends, Request

from backend.models.review import GitHubAnalyzeRequest, ReviewDocument
from backend.models.user import UserPublic
from backend.services.auth_service import get_current_user
from backend.services.github_service import fetch_repo_files
from backend.services.review_service import create_review
from backend.utils.rate_limiter import limiter

router = APIRouter(prefix="/github", tags=["GitHub Analyzer"])


@router.post(
    "/analyze",
    response_model=list[ReviewDocument],
    summary="Analyze a GitHub repository",
    description="Fetch files from a public GitHub repo and run AI review on each file.",
)
@limiter.limit("10/minute")  # SECURITY: Rate limit — GitHub + Groq calls are expensive
async def analyze_github_repo(
    request: Request,
    body: GitHubAnalyzeRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    """
    GitHub repo analysis flow:
    1. Validate and parse the GitHub URL (strict regex — prevents SSRF)
    2. Fetch supported source files via GitHub REST API
    3. Run AI review on each file via Groq
    4. Store all reviews in MongoDB
    5. Return list of review results
    """
    # Fetch files from GitHub (URL already validated in the service)
    files = await fetch_repo_files(body.repo_url, max_files=body.max_files)

    # Analyze each file with AI
    reviews = []
    for file_info in files:
        review = await create_review(
            code=file_info["content"],
            language=file_info["language"],
            user_id=current_user.id,
            filename=file_info["filename"],
            source="github",
            repo_url=body.repo_url,
        )
        reviews.append(review)

    return reviews
