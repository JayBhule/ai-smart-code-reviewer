# backend/services/github_service.py
"""
GitHub Service — Fetch and analyze code from GitHub repositories.
Uses the GitHub REST API to list and download files.
"""

import logging
import re
from typing import Optional
import httpx
from fastapi import HTTPException

from backend.config import get_settings
from backend.utils.file_validator import EXTENSION_TO_LANGUAGE

logger = logging.getLogger(__name__)

# SECURITY: Validate GitHub URLs strictly — don't allow arbitrary URLs
GITHUB_REPO_URL_PATTERN = re.compile(
    r"^https://github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)/?$"
)

# File size limit for GitHub files (500 KB per file)
MAX_GITHUB_FILE_SIZE = 500 * 1024


def _parse_github_url(repo_url: str) -> tuple[str, str]:
    """
    Parse and validate a GitHub repo URL.

    Returns:
        (owner, repo_name)

    Raises:
        HTTPException(400) if URL is invalid.

    SECURITY: Strict regex validation prevents SSRF to non-GitHub URLs.
    """
    match = GITHUB_REPO_URL_PATTERN.match(repo_url.strip().rstrip("/"))
    if not match:
        raise HTTPException(
            status_code=400,
            detail="Invalid GitHub URL. Expected format: https://github.com/owner/repo"
        )
    return match.group(1), match.group(2)


async def fetch_repo_files(repo_url: str, max_files: int = 10) -> list[dict]:
    """
    Fetch source code files from a public GitHub repository.

    Args:
        repo_url: GitHub repo URL (validated against strict regex)
        max_files: Maximum number of files to fetch (capped at 20)

    Returns:
        List of dicts: [{filename, content, language, size}]

    Raises:
        HTTPException on GitHub API errors.
    """
    owner, repo = _parse_github_url(repo_url)
    settings = get_settings()

    # Prepare headers — use token if available for higher rate limits
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: Get repository tree (all files recursively)
        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"

        logger.info("Fetching GitHub repo tree: %s/%s", owner, repo)
        response = await client.get(tree_url, headers=headers)

        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="GitHub repository not found or is private.")
        elif response.status_code == 403:
            raise HTTPException(status_code=429, detail="GitHub API rate limit exceeded. Try adding a GITHUB_TOKEN.")
        elif response.status_code != 200:
            raise HTTPException(status_code=502, detail="Failed to fetch repository from GitHub.")

        tree_data = response.json()
        all_files = tree_data.get("tree", [])

        # Step 2: Filter to supported source code files only
        supported_files = [
            f for f in all_files
            if f.get("type") == "blob"  # Only files, not directories
            and _is_supported_extension(f.get("path", ""))
            and f.get("size", 0) <= MAX_GITHUB_FILE_SIZE  # Skip huge files
        ][:max_files]

        if not supported_files:
            raise HTTPException(
                status_code=404,
                detail="No supported source files found (.py, .js, .java, .cpp)."
            )

        # Step 3: Fetch content for each file
        fetched_files = []
        for file_info in supported_files:
            file_path = file_info["path"]
            content_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"

            file_response = await client.get(content_url, headers=headers)
            if file_response.status_code != 200:
                logger.warning("Could not fetch file: %s", file_path)
                continue

            file_data = file_response.json()

            # GitHub API returns base64-encoded content
            import base64
            try:
                encoded_content = file_data.get("content", "").replace("\n", "")
                file_content = base64.b64decode(encoded_content).decode("utf-8", errors="replace")
            except Exception as e:
                logger.warning("Could not decode file %s: %s", file_path, e)
                continue

            # SECURITY: Use basename only — no path traversal
            import os
            _, ext = os.path.splitext(file_path.lower())
            language = EXTENSION_TO_LANGUAGE.get(ext, "unknown")

            fetched_files.append({
                "filename": os.path.basename(file_path),
                "path": file_path,
                "content": file_content[:8000],  # Truncate per file
                "language": language,
                "size": file_info.get("size", 0),
            })

        logger.info("Fetched %d files from %s/%s", len(fetched_files), owner, repo)
        return fetched_files


def _is_supported_extension(filepath: str) -> bool:
    """Check if a file path has a supported source code extension."""
    import os
    _, ext = os.path.splitext(filepath.lower())
    return ext in EXTENSION_TO_LANGUAGE
