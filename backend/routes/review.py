# backend/routes/review.py
"""
Code Review Routes — Upload, analyze, and retrieve reviews.
"""

from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from backend.models.review import ReviewDocument, ReviewRequest, ReviewSummary
from backend.models.user import UserPublic
from backend.services.auth_service import get_current_user
from backend.services.review_service import (
    create_review,
    delete_review,
    get_review_by_id,
    get_review_history,
)
from backend.utils.file_validator import validate_upload
from backend.utils.rate_limiter import limiter

router = APIRouter(prefix="/review", tags=["Code Review"])


@router.post(
    "/analyze/paste",
    response_model=ReviewDocument,
    summary="Analyze pasted code",
    description="Submit code as text and receive a full AI-powered review.",
)
@limiter.limit("10/minute")  # SECURITY: Rate limit AI calls (costly + abuse prevention)
async def analyze_pasted_code(
    request: Request,
    review_request: ReviewRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    """Analyze code submitted as text in the request body."""
    return await create_review(
        code=review_request.code,
        language=review_request.language,
        user_id=current_user.id,
        filename=review_request.filename,
        source="paste",
    )


@router.post(
    "/analyze/upload",
    response_model=ReviewDocument,
    summary="Analyze uploaded code file",
    description="Upload a source code file (.py, .js, .java, .cpp) for AI review.",
)
@limiter.limit("10/minute")
async def analyze_uploaded_file(
    request: Request,
    file: UploadFile = File(..., description="Source code file to review"),
    current_user: UserPublic = Depends(get_current_user),
):
    """
    Upload a file and analyze it.
    SECURITY: File is validated for type and size, processed in memory (not saved to disk).
    """
    code, language, safe_filename = await validate_upload(file)

    return await create_review(
        code=code,
        language=language,
        user_id=current_user.id,
        filename=safe_filename,
        source="upload",
    )


@router.get(
    "/history",
    response_model=list[ReviewSummary],
    summary="Get your review history",
    description="Returns a paginated list of your past code reviews.",
)
async def get_history(
    skip: int = 0,
    limit: int = 20,
    current_user: UserPublic = Depends(get_current_user),
):
    """
    Get review history for the authenticated user.
    SECURITY: user_id comes from verified JWT — users can only see their own reviews.
    """
    # Cap limit to prevent large data dumps
    limit = min(limit, 50)
    return await get_review_history(current_user.id, skip=skip, limit=limit)


@router.get(
    "/{review_id}",
    response_model=ReviewDocument,
    summary="Get a specific review",
    description="Retrieve a full review by ID. Only the owner can access their reviews.",
)
async def get_review(
    review_id: str,
    current_user: UserPublic = Depends(get_current_user),
):
    """
    Get a single review by ID.
    SECURITY: Ownership is validated in the service — returns 404 if user doesn't own it.
    """
    return await get_review_by_id(review_id, current_user.id)


@router.delete(
    "/{review_id}",
    summary="Delete a review",
    description="Delete one of your reviews permanently.",
)
async def remove_review(
    review_id: str,
    current_user: UserPublic = Depends(get_current_user),
):
    """Delete a review. Only the owner can delete it."""
    await delete_review(review_id, current_user.id)
    return {"message": "Review deleted successfully."}
