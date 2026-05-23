# backend/services/ai_service.py
"""
AI Service — Groq API Integration.
This is where the LLM magic happens!
Sends code to Groq and parses the structured JSON response.
"""

import json
import logging
from groq import AsyncGroq
from backend.config import get_settings
from backend.models.review import AIReviewResult, ReviewScores
from prompts.review_prompt import SYSTEM_PROMPT, build_review_prompt

logger = logging.getLogger(__name__)


def get_groq_client() -> AsyncGroq:
    """Create and return an async Groq client."""
    settings = get_settings()
    return AsyncGroq(api_key=settings.groq_api_key)


async def analyze_code(code: str, language: str) -> AIReviewResult:
    """
    Send code to Groq LLM and get a structured review.

    Args:
        code: The source code to analyze
        language: Programming language name

    Returns:
        AIReviewResult with parsed structured data.

    Raises:
        ValueError: If the LLM returns malformed JSON we can't parse.
    """
    settings = get_settings()
    client = get_groq_client()

    user_prompt = build_review_prompt(code, language)

    logger.info("Sending code to Groq API (model: %s, language: %s)", settings.groq_model, language)

    # Call the Groq API
    response = await client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,        # Low temperature = more consistent, less creative
        max_tokens=4096,        # Enough for a detailed review
        response_format={"type": "json_object"},  # Force JSON output mode
    )

    raw_content = response.choices[0].message.content
    logger.info("Groq API response received (%d chars)", len(raw_content))

    # Parse and validate the JSON response
    return _parse_ai_response(raw_content)


def _parse_ai_response(raw_json: str) -> AIReviewResult:
    """
    Parse the raw JSON string from the LLM into our AIReviewResult model.
    Handles cases where the LLM returns slightly malformed data gracefully.
    """
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse LLM JSON response: %s", e)
        # Return a fallback result instead of crashing
        return _fallback_result("AI returned an unparseable response. Please try again.")

    try:
        # Validate scores exist and are in range
        scores_data = data.get("scores", {})
        scores = ReviewScores(
            readability=_clamp(scores_data.get("readability", 5.0)),
            performance=_clamp(scores_data.get("performance", 5.0)),
            security=_clamp(scores_data.get("security", 5.0)),
            maintainability=_clamp(scores_data.get("maintainability", 5.0)),
            overall=_clamp(scores_data.get("overall", 5.0)),
        )

        # Parse bugs — handle if LLM returns strings instead of objects
        bugs = []
        for bug in data.get("bugs", []):
            if isinstance(bug, dict):
                bugs.append({
                    "line": bug.get("line"),
                    "description": str(bug.get("description", "")),
                    "severity": bug.get("severity", "medium"),
                })

        # Parse improvements
        improvements = []
        for imp in data.get("improvements", []):
            if isinstance(imp, dict):
                improvements.append({
                    "description": str(imp.get("description", "")),
                    "example": imp.get("example"),
                })

        # Parse security issues
        security_issues = []
        for issue in data.get("security_issues", []):
            if isinstance(issue, dict):
                security_issues.append({
                    "description": str(issue.get("description", "")),
                    "cwe": issue.get("cwe"),
                })

        return AIReviewResult(
            summary=str(data.get("summary", "No summary provided.")),
            readability_feedback=data.get("readability_feedback"),
            logic_analysis=data.get("logic_analysis"),
            bugs=bugs,
            improvements=improvements,
            security_issues=security_issues,
            scores=scores,
        )

    except Exception as e:
        logger.error("Failed to construct AIReviewResult: %s", e)
        return _fallback_result(f"Analysis completed but result parsing failed: {str(e)}")


def _clamp(value, min_val: float = 0.0, max_val: float = 10.0) -> float:
    """Clamp a score value between min and max."""
    try:
        return max(min_val, min(max_val, float(value)))
    except (TypeError, ValueError):
        return 5.0  # Safe default


def _fallback_result(error_message: str) -> AIReviewResult:
    """Return a safe fallback result when parsing fails."""
    return AIReviewResult(
        summary=error_message,
        bugs=[],
        improvements=[],
        security_issues=[],
        scores=ReviewScores(
            readability=0, performance=0, security=0, maintainability=0, overall=0
        ),
    )
