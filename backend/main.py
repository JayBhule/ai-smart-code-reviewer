# backend/main.py
"""
FastAPI Application Entry Point.
Sets up the app, middleware, routes, and lifespan events.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from backend.config import get_settings
from backend.database import connect_db, close_db
from backend.routes import auth, review, github_analyzer, export
from backend.utils.rate_limiter import limiter

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan (startup/shutdown) ───────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Connect to database on startup, disconnect on shutdown."""
    await connect_db()
    yield
    await close_db()


# ── FastAPI App ───────────────────────────────────────────────────────────────
settings = get_settings()

app = FastAPI(
    title="AI Smart Code Reviewer API",
    description=(
        "AI-powered platform for automated code review. "
        "Upload code files or paste code to get detailed bug detection, "
        "improvement suggestions, and quality scores."
    ),
    version="1.0.0",
    docs_url="/docs",          # Swagger UI
    redoc_url="/redoc",        # ReDoc UI
    lifespan=lifespan,
)

# ── Rate Limiter ─────────────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ── CORS Middleware ───────────────────────────────────────────────────────────
# SECURITY: Only allow configured frontend origins — no wildcard *
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],   # Only methods we actually use
    allow_headers=["Authorization", "Content-Type"],
)


# ── Security Headers Middleware ───────────────────────────────────────────────
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """
    Add security headers to every response.
    SECURITY: These headers protect against XSS, clickjacking, and MIME sniffing.
    """
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "frame-ancestors 'none';"  # Prevents clickjacking
    )
    return response


# ── Global Error Handlers ─────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    SECURITY: Catch-all to prevent internal error details from leaking to clients.
    Logs the real error server-side, sends generic message to client.
    """
    logger.error("Unhandled exception on %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal error occurred. Please try again later."},
    )


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(review.router)
app.include_router(github_analyzer.router)
app.include_router(export.router)


# ── Health Check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health_check():
    """Simple health check endpoint — no auth required."""
    return {"status": "ok", "service": "AI Smart Code Reviewer API"}


@app.get("/", tags=["System"])
async def root():
    """Root endpoint with API info."""
    return {
        "message": "AI Smart Code Reviewer API",
        "version": "1.0.0",
        "docs": "/docs",
    }
