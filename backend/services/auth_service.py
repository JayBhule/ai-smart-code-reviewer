# backend/services/auth_service.py
"""
Authentication Service.
Handles user registration, login, and token-based identity.
"""

import logging
from datetime import datetime
from typing import Optional
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from backend.database import get_database
from backend.models.user import UserCreate, UserInDB, UserPublic, TokenResponse
from backend.utils.security import hash_password, verify_password, create_access_token, verify_token

logger = logging.getLogger(__name__)

# HTTP Bearer token extractor
bearer_scheme = HTTPBearer()


async def register_user(user_data: UserCreate) -> TokenResponse:
    """
    Register a new user.
    - Checks for duplicate email
    - Hashes password with bcrypt
    - Stores user in MongoDB
    - Returns JWT token immediately (so user is logged in after signup)

    SECURITY: Password is hashed BEFORE storage. Original never saved.
    """
    db = get_database()

    # Check if email already exists (case-insensitive)
    existing = await db.users.find_one({"email": user_data.email.lower()})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists."
        )

    # Hash the password — NEVER store plaintext
    hashed = hash_password(user_data.password)

    user_doc = {
        "name": user_data.name.strip(),
        "email": user_data.email.lower(),  # Normalize email to lowercase
        "hashed_password": hashed,
        "created_at": datetime.utcnow(),
        "is_active": True,
    }

    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)

    logger.info("New user registered: %s", user_id)  # Log ID only, NOT email/password

    token, expires_in = create_access_token(user_id, user_data.email.lower())

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserPublic(
            id=user_id,
            name=user_data.name.strip(),
            email=user_data.email.lower(),
            created_at=user_doc["created_at"],
        )
    )


async def authenticate_user(email: str, password: str) -> TokenResponse:
    """
    Authenticate a user by email and password.

    SECURITY:
    - Returns the SAME generic error for wrong email OR wrong password.
      This prevents "user enumeration" attacks (attacker learning if an email exists).
    - Does NOT log the password on failure.
    """
    db = get_database()
    generic_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    user_doc = await db.users.find_one({"email": email.lower()})
    if not user_doc:
        logger.warning("Login attempt for non-existent account")  # Don't log email
        raise generic_error

    if not verify_password(password, user_doc["hashed_password"]):
        logger.warning("Failed login attempt for user ID: %s", str(user_doc["_id"]))
        raise generic_error

    if not user_doc.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated."
        )

    user_id = str(user_doc["_id"])
    token, expires_in = create_access_token(user_id, user_doc["email"])

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserPublic(
            id=user_id,
            name=user_doc["name"],
            email=user_doc["email"],
            created_at=user_doc["created_at"],
        )
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> UserPublic:
    """
    FastAPI dependency that extracts and validates the JWT from the Authorization header.
    Use this in route handlers that require authentication:

        @router.get("/protected")
        async def protected_route(user: UserPublic = Depends(get_current_user)):
            ...

    SECURITY: Validates token signature AND expiry on every request.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = verify_token(credentials.credentials)
    if not payload:
        raise credentials_exception

    user_id: Optional[str] = payload.get("sub")
    if not user_id:
        raise credentials_exception

    # Verify user still exists in DB (handles deleted accounts)
    db = get_database()
    try:
        user_doc = await db.users.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise credentials_exception

    if not user_doc or not user_doc.get("is_active", True):
        raise credentials_exception

    return UserPublic(
        id=user_id,
        name=user_doc["name"],
        email=user_doc["email"],
        created_at=user_doc["created_at"],
    )
