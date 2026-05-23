# backend/database.py
"""
MongoDB connection using Motor (async driver).
Motor is the async-compatible version of PyMongo — perfect for FastAPI.
"""

import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from backend.config import get_settings

logger = logging.getLogger(__name__)

# Global client reference (set on startup, closed on shutdown)
_client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    """
    Create MongoDB connection on app startup.
    Called by FastAPI lifespan context manager.
    """
    global _client
    settings = get_settings()

    logger.info("Connecting to MongoDB...")
    _client = AsyncIOMotorClient(settings.mongodb_uri)

    # Ping to verify connection is alive
    await _client.admin.command("ping")
    logger.info("✅ MongoDB connected successfully.")

    # Create indexes for performance & data integrity
    db = get_database()
    await db.users.create_index("email", unique=True)   # No duplicate emails
    await db.reviews.create_index("user_id")             # Fast lookup by user
    await db.reviews.create_index("created_at")          # Fast sort by date
    logger.info("✅ MongoDB indexes created.")


async def close_db() -> None:
    """
    Close MongoDB connection on app shutdown.
    """
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed.")


def get_database() -> AsyncIOMotorDatabase:
    """
    Returns the main database handle.
    Used as a FastAPI dependency in route handlers.
    """
    if _client is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    settings = get_settings()
    return _client[settings.mongodb_db_name]
