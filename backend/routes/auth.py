# backend/routes/auth.py
"""
Authentication Routes — Register and Login endpoints.
"""

from fastapi import APIRouter, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from backend.models.user import UserCreate, UserLogin, TokenResponse
from backend.services.auth_service import register_user, authenticate_user
from backend.utils.rate_limiter import limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    summary="Register a new user account",
    description="Creates a new account and returns a JWT access token.",
)
@limiter.limit("5/minute")  # SECURITY: Rate limit to prevent mass account creation
async def register(request: Request, user_data: UserCreate):
    """
    Register endpoint.
    - Validates input with UserCreate Pydantic model
    - Hashes password with bcrypt
    - Returns JWT token on success
    """
    return await register_user(user_data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login to your account",
    description="Authenticate with email/password and receive a JWT token.",
)
@limiter.limit("5/minute")  # SECURITY: Rate limit to prevent brute force attacks
async def login(request: Request, credentials: UserLogin):
    """
    Login endpoint.
    - Returns same generic error for wrong email OR wrong password (prevents enumeration)
    - Password verified with constant-time bcrypt comparison
    """
    return await authenticate_user(credentials.email, credentials.password)
