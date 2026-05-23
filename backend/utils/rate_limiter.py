# backend/utils/rate_limiter.py
"""
Rate limiting setup using SlowAPI (a FastAPI-compatible wrapper around limits library).
Prevents abuse of auth and review endpoints.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

# ─── Global Limiter Instance ─────────────────────────────────────────────────
# Uses the client's IP address as the rate limit key.
# In production behind a proxy, configure to use X-Forwarded-For header.
limiter = Limiter(key_func=get_remote_address)
