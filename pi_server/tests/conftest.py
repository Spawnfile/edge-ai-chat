"""Test fixtures and configuration."""

import sys
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

# Add pi_server to path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from database.connection import Base
from database.models import Session, Message


@pytest_asyncio.fixture
async def async_engine():
    """Create async engine with SQLite for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(async_engine):
    """Create async session for testing."""
    async_session_factory = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def sample_session(db_session):
    """Create a sample session for testing."""
    session = Session(
        title="Test Session",
        model="test-model",
    )
    db_session.add(session)
    await db_session.commit()
    await db_session.refresh(session)
    return session


@pytest_asyncio.fixture
async def sample_session_with_messages(db_session, sample_session):
    """Create a sample session with messages for testing."""
    messages = [
        Message(
            session_id=sample_session.id,
            role="user",
            content="Hello, how are you?",
        ),
        Message(
            session_id=sample_session.id,
            role="assistant",
            content="I'm doing well, thank you! How can I help you today?",
        ),
        Message(
            session_id=sample_session.id,
            role="user",
            content="Tell me about Python.",
        ),
    ]
    for msg in messages:
        db_session.add(msg)
    await db_session.commit()

    # Refresh session to get messages
    await db_session.refresh(sample_session)
    return sample_session


@pytest.fixture
def sample_uuid():
    """Generate a sample UUID for testing."""
    return uuid4()
