# backend/config.py
"""
Application configuration loaded from environment variables.
Uses pydantic-settings so all values are typed and validated.
If a required secret is missing, the app will raise an error on startup.
"""

import logging
import secrets
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """All app settings pulled from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Groq LLM ─────────────────────────────────────────────────────────────
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"

    # ── MongoDB ───────────────────────────────────────────────────────────────
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "code_reviewer"

    # ── JWT Authentication ────────────────────────────────────────────────────
    # SECURITY: jwt_secret_key must come from env; no hardcoded fallback.
    # If not set, we generate an ephemeral key and log a severe warning.
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"           # Hardcoded — NEVER derive from token
    jwt_access_token_expire_minutes: int = 30

    # ── GitHub ────────────────────────────────────────────────────────────────
    github_token: str = ""

    # ── Server ───────────────────────────────────────────────────────────────
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    backend_url: str = "http://127.0.0.1:8000"

    # ── CORS ─────────────────────────────────────────────────────────────────
    frontend_origins: str = "http://localhost:8501,http://127.0.0.1:8501"

    # ── Rate Limits ───────────────────────────────────────────────────────────
    auth_rate_limit: int = 5
    review_rate_limit: int = 10

    def get_jwt_secret(self) -> str:
        """
        Returns JWT secret from env.
        If not configured, generates a one-time ephemeral secret and warns.
        WARNING: Ephemeral secrets mean tokens are invalidated on restart.
        This is acceptable for local dev, NOT for production.
        """
        if self.jwt_secret_key:
            return self.jwt_secret_key
        # SECURITY: No literal fallback — generate cryptographically strong random key
        ephemeral = secrets.token_hex(32)
        logger.warning(
            "⚠️  JWT_SECRET_KEY is not set! Using ephemeral secret. "
            "All tokens will be invalidated on restart. "
            "Set JWT_SECRET_KEY in your .env for production!"
        )
        return ephemeral

    def get_allowed_origins(self) -> list[str]:
        """Parse comma-separated FRONTEND_ORIGINS into a list."""
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance — created once per application lifetime."""
    return Settings()
