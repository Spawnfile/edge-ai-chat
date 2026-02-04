"""Async database connection management."""

import sys
from pathlib import Path

# Add shared module to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from shared.config import get_config

Base = declarative_base()

# Global engine and session factory
_engine = None
_async_session_factory = None
_db_available = False


async def init_db():
    """Initialize database connection."""
    global _engine, _async_session_factory, _db_available

    config = get_config()

    if not config.DATABASE_URL:
        print("DATABASE_URL not configured, running without session persistence")
        _db_available = False
        return False

    try:
        _engine = create_async_engine(
            config.DATABASE_URL,
            echo=False,
            pool_pre_ping=True,
        )

        _async_session_factory = async_sessionmaker(
            _engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

        # Test connection
        async with _engine.begin() as conn:
            await conn.run_sync(lambda c: None)

        _db_available = True
        print("Database connection established")
        return True

    except Exception as e:
        print(f"Database connection failed: {e}")
        print("Running without session persistence")
        _db_available = False
        return False


async def close_db():
    """Close database connection."""
    global _engine, _db_available

    if _engine:
        await _engine.dispose()
        _engine = None
        _db_available = False


def is_db_available() -> bool:
    """Check if database is available."""
    return _db_available


async def get_db():
    """Get database session as async generator for FastAPI dependency."""
    if not _db_available or _async_session_factory is None:
        yield None
        return

    async with _async_session_factory() as session:
        yield session
