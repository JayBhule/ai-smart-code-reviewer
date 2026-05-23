# database/init_db.py
"""
MongoDB Database Initialization Script.
Run this ONCE to set up your MongoDB indexes before starting the app.

Usage:
    cd ai_smart_code_reviewer
    python database/init_db.py
"""

import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

# Load .env file
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_database():
    """Create all MongoDB indexes for optimal performance."""
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGODB_DB_NAME", "code_reviewer")

    logger.info("Connecting to MongoDB at: %s", mongodb_uri)
    client = AsyncIOMotorClient(mongodb_uri)
    db = client[db_name]

    # ── Users Collection ────────────────────────────────────────────────────────
    logger.info("Creating indexes for 'users' collection...")
    await db.users.create_index("email", unique=True)  # Unique email constraint
    logger.info("  ✅ Unique index on users.email")

    # ── Reviews Collection ──────────────────────────────────────────────────────
    logger.info("Creating indexes for 'reviews' collection...")
    await db.reviews.create_index("user_id")                    # Filter by owner
    await db.reviews.create_index("created_at")                 # Sort by date
    await db.reviews.create_index([("user_id", 1), ("created_at", -1)])  # Compound: user + newest first
    logger.info("  ✅ Indexes on reviews.user_id and reviews.created_at")

    # Test connection works
    await client.admin.command("ping")
    logger.info("✅ MongoDB initialized successfully for database: '%s'", db_name)

    client.close()


if __name__ == "__main__":
    asyncio.run(init_database())
