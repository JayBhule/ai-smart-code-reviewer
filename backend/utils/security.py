# backend/utils/security.py
"""
Security utilities: password hashing and JWT token management.
SECURITY: All cryptographic operations use established libraries (passlib, python-jose).
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from backend.config import get_settings

logger = logging.getLogger(__name__)

# ─── Password Hashing ────────────────────────────────────────────────────────
# SECURITY: bcrypt with auto-generated unique salt per password.
# deprecated="auto" means old hashes get auto-upgraded on next login.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """
    Hash a plaintext password using bcrypt.
    Returns the hashed string to store in the database.
    NEVER store the plain password.
    """
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plaintext password against its bcrypt hash.
    Returns True if they match, False otherwise.
    SECURITY: Uses constant-time comparison to prevent timing attacks.
    """
    return pwd_context.verify(plain_password, hashed_password)


# ─── JWT Token Management ────────────────────────────────────────────────────

def create_access_token(user_id: str, email: str) -> tuple[str, int]:
    """
    Create a signed JWT access token.

    Returns:
        (token_string, expires_in_seconds)

    SECURITY:
    - Algorithm hardcoded as HS256 — NEVER derived from token header.
    - 'exp' claim always set — expired tokens are rejected.
    - Secret loaded from env via get_settings().get_jwt_secret().
    """
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": user_id,          # Subject: user's MongoDB ID
        "email": email,
        "exp": expire,           # Expiration claim — MUST be validated
        "iat": datetime.now(timezone.utc),  # Issued at
    }

    token = jwt.encode(
        payload,
        settings.get_jwt_secret(),
        algorithm=settings.jwt_algorithm,  # Hardcoded — never from token
    )
    return token, int(expires_delta.total_seconds())


def verify_token(token: str) -> Optional[dict]:
    """
    Decode and verify a JWT token.

    Returns the payload dict if valid, None if invalid/expired.

    SECURITY:
    - Algorithm hardcoded in verification — prevents algorithm confusion attacks.
    - Checks 'exp' claim automatically via python-jose.
    - Rejects 'none' algorithm by only accepting configured algorithm.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.get_jwt_secret(),
            algorithms=[settings.jwt_algorithm],  # Strict allowlist — rejects 'none'
            options={"verify_exp": True},          # Always verify expiry
        )
        return payload
    except JWTError as e:
        # SECURITY: Log the error type but NOT the token value
        logger.warning("JWT verification failed: %s", type(e).__name__)
        return None
