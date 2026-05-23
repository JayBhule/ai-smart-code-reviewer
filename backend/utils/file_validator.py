# backend/utils/file_validator.py
"""
File upload validation utilities.
SECURITY: Only allow specific file types, enforce size limits,
validate content — not just the file extension.
"""

import os
from fastapi import HTTPException, UploadFile

# ─── Allowlists ──────────────────────────────────────────────────────────────
# SECURITY: Strict allowlist — anything not in this list is rejected.
ALLOWED_EXTENSIONS = {".py", ".js", ".java", ".cpp"}

ALLOWED_MIME_TYPES = {
    "text/x-python",
    "text/x-script.python",
    "application/x-python-code",
    "text/javascript",
    "application/javascript",
    "text/x-java-source",
    "text/x-java",
    "text/x-c++src",
    "text/x-c",
    "text/plain",          # Many editors save code as text/plain
    "application/octet-stream",  # Generic fallback some OS use
}

EXTENSION_TO_LANGUAGE = {
    ".py": "python",
    ".js": "javascript",
    ".java": "java",
    ".cpp": "cpp",
}

# SECURITY: 1 MB max file size to prevent DoS via large uploads
MAX_FILE_SIZE_BYTES = 1 * 1024 * 1024  # 1 MB


async def validate_upload(file: UploadFile) -> tuple[str, str]:
    """
    Validate an uploaded file for:
    1. Allowed extension (allowlist)
    2. File size (≤ 1 MB)

    Returns:
        (language, sanitized_filename)

    Raises:
        HTTPException(400) on any violation.

    SECURITY NOTE: Files are read into memory and NOT written to disk.
    python-magic for deep MIME inspection is listed as a TODO because
    it requires libmagic system library which may not be available in
    all deployment environments.
    TODO(security): Add python-magic MIME content-type inspection once
    libmagic is confirmed available in the deployment environment.
    """
    # SECURITY: Only use basename — strip any path traversal sequences
    original_filename = file.filename or "uploaded_file"
    safe_filename = os.path.basename(original_filename)

    # Validate extension against allowlist
    _, ext = os.path.splitext(safe_filename.lower())
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not allowed. Supported: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Read file content into memory (not saved to disk)
    content = await file.read()

    # Validate file size
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE_BYTES // 1024} KB."
        )

    # Validate file is not empty
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Decode content as UTF-8 text (source code must be text)
    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must be a valid UTF-8 text file."
        )

    language = EXTENSION_TO_LANGUAGE[ext]
    return text_content, language, safe_filename


def detect_language_from_extension(filename: str) -> str:
    """
    Infer programming language from file extension.
    Returns 'unknown' if extension is not recognized.
    """
    _, ext = os.path.splitext(filename.lower())
    return EXTENSION_TO_LANGUAGE.get(ext, "unknown")
