# backend/models/user.py
"""
Pydantic models for User data.
These define what data looks like coming IN (requests) and going OUT (responses).
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    """Data required to register a new user."""
    name: str = Field(..., min_length=2, max_length=50, description="Display name")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(..., min_length=8, max_length=128, description="Password (min 8 chars)")

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """
        Basic password strength validation.
        SECURITY: Ensure users can't set trivially weak passwords.
        TODO(security): Consider integrating a leaked-password detection API (e.g., HaveIBeenPwned).
        """
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        # Allow all characters — don't restrict what users can use
        return v

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, v: str) -> str:
        """Strip whitespace from name."""
        return v.strip()


class UserLogin(BaseModel):
    """Data required to log in."""
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserInDB(BaseModel):
    """
    Full user document as stored in MongoDB.
    SECURITY: Never expose this model directly in API responses — use UserPublic.
    """
    id: Optional[str] = None
    name: str
    email: str
    hashed_password: str       # bcrypt hash — NEVER the plaintext password
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True


class UserPublic(BaseModel):
    """
    Safe user data to return in API responses.
    SECURITY: Excludes hashed_password and any internal fields.
    """
    id: str
    name: str
    email: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT token returned after successful login/register."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int        # seconds until expiry
    user: UserPublic
