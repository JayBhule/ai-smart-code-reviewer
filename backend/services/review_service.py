# backend/services/review_service.py
"""
Review Service — Business logic for creating and fetching code reviews.
Connects the AI service output to MongoDB storage.
"""

import hashlib
import logging
from datetime import datetime
from typing import Optional
from bson import ObjectId
from fastapi import HTTPException, status

from backend.database import get_database
from backend.models.review import AIReviewResult, ReviewDocument, ReviewSummary
from backend.services.ai_service import analyze_code

logger = logging.getLogger(__name__)


def _code_hash(code: str, language: str) -> str:
    """Return a stable SHA-256 fingerprint of the code + language pair."""
    raw = f"{language}::{code}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


async def create_review(
    code: str,
    language: str,
    user_id: str,
    filename: Optional[str] = None,
    source: str = "paste",
    repo_url: Optional[str] = None,
) -> ReviewDocument:
    """
    Orchestrates the full review pipeline:
    1. Check if identical code+language was already reviewed (cache by hash)
    2. If cached — reuse the stored AI result to ensure consistent ratings
    3. Otherwise call AI service and store the result

    Args:
        code: Source code to review
        language: Programming language
        user_id: ID of the authenticated user (owner)
        filename: Original filename if uploaded
        source: "paste" | "upload" | "github"
        repo_url: GitHub repo URL for github-sourced reviews
    """
    db = get_database()
    hash_key = _code_hash(code, language)

    # ── Step 1: Check for a previously cached result for this exact code ──────
    cached_doc = await db.reviews.find_one(
        {"code_hash": hash_key},
        sort=[("created_at", -1)],   # Use the most recent cached result
    )

    if cached_doc:
        logger.info(
            "Cache HIT for code_hash=%s — reusing stored AI result (no LLM call)",
            hash_key[:12],
        )
        cached_result = AIReviewResult(**cached_doc["result"])
    else:
        # ── Step 2: Get fresh AI analysis from Groq ───────────────────────────
        logger.info(
            "Cache MISS for code_hash=%s — calling Groq (language: %s)",
            hash_key[:12],
            language,
        )
        cached_result = await analyze_code(code, language)

    # ── Step 3: Always store a new review document for this user's history ────
    review_doc = {
        "user_id": user_id,                          # SECURITY: ownership stored on creation
        "filename": filename,
        "language": language,
        "code_snippet": code[:500],                   # Store preview only, not full code
        "code_hash": hash_key,                        # For cache lookups on re-submission
        "result": cached_result.model_dump(),
        "source": source,
        "repo_url": repo_url,
        "created_at": datetime.utcnow(),
    }

    insert_result = await db.reviews.insert_one(review_doc)
    review_id = str(insert_result.inserted_id)

    logger.info("Review saved to DB with ID: %s", review_id)

    return ReviewDocument(
        id=review_id,
        user_id=user_id,
        filename=filename,
        language=language,
        code_snippet=code[:500],
        result=cached_result,
        source=source,
        repo_url=repo_url,
        created_at=review_doc["created_at"],
    )


async def get_review_history(user_id: str, skip: int = 0, limit: int = 20) -> list[ReviewSummary]:
    """
    Fetch paginated review history for a user.

    SECURITY: Only returns reviews owned by user_id.
    The user_id comes from the verified JWT, not from request parameters.
    """
    db = get_database()

    cursor = db.reviews.find(
        {"user_id": user_id},              # SECURITY: filter by owner
        {"result.bugs": 0, "result.improvements": 0, "result.security_issues": 0}  # Lightweight
    ).sort("created_at", -1).skip(skip).limit(limit)

    reviews = []
    async for doc in cursor:
        reviews.append(ReviewSummary(
            id=str(doc["_id"]),
            filename=doc.get("filename"),
            language=doc.get("language", "unknown"),
            overall_score=doc.get("result", {}).get("scores", {}).get("overall", 0),
            created_at=doc.get("created_at", datetime.utcnow()),
            summary=doc.get("result", {}).get("summary", "")[:150],  # Truncate for list view
        ))

    return reviews


async def get_review_by_id(review_id: str, user_id: str) -> ReviewDocument:
    """
    Fetch a single review by ID.

    SECURITY: Validates that the requesting user OWNS this review.
    If user_id doesn't match, returns 404 (not 403) to avoid leaking existence.
    """
    db = get_database()

    try:
        oid = ObjectId(review_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Review not found.")

    doc = await db.reviews.find_one({"_id": oid})

    # SECURITY: Return 404 whether review doesn't exist OR user doesn't own it
    if not doc or doc.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Review not found.")

    return ReviewDocument(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        filename=doc.get("filename"),
        language=doc.get("language", "unknown"),
        code_snippet=doc.get("code_snippet", ""),
        result=AIReviewResult(**doc["result"]),
        source=doc.get("source", "paste"),
        repo_url=doc.get("repo_url"),
        created_at=doc.get("created_at", datetime.utcnow()),
    )


async def delete_review(review_id: str, user_id: str) -> None:
    """
    Delete a review. Only the owner can delete their own review.
    """
    db = get_database()

    try:
        oid = ObjectId(review_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Review not found.")

    result = await db.reviews.delete_one({"_id": oid, "user_id": user_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Review not found.")
