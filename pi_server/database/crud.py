"""CRUD operations for sessions and messages."""

from typing import Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Session, Message


def generate_title(content: str, max_length: int = 50) -> str:
    """Generate session title from first message content."""
    title = content.strip()
    if len(title) > max_length:
        title = title[:max_length].rsplit(" ", 1)[0] + "..."
    return title


async def create_session(
    db: AsyncSession,
    model: Optional[str] = None,
    title: Optional[str] = None,
) -> Session:
    """Create a new session."""
    session = Session(model=model, title=title)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


async def get_session(db: AsyncSession, session_id: UUID) -> Optional[Session]:
    """Get session by ID with messages."""
    result = await db.execute(
        select(Session)
        .options(selectinload(Session.messages))
        .where(Session.id == session_id)
    )
    return result.scalar_one_or_none()


async def get_all_sessions(db: AsyncSession, limit: int = 50) -> list[Session]:
    """Get all sessions ordered by updated_at desc."""
    result = await db.execute(
        select(Session)
        .order_by(desc(Session.updated_at))
        .limit(limit)
    )
    return list(result.scalars().all())


async def delete_session(db: AsyncSession, session_id: UUID) -> bool:
    """Delete a session and all its messages."""
    session = await get_session(db, session_id)
    if session:
        await db.delete(session)
        await db.commit()
        return True
    return False


async def update_session_title(
    db: AsyncSession,
    session_id: UUID,
    title: str,
) -> Optional[Session]:
    """Update session title."""
    session = await get_session(db, session_id)
    if session:
        session.title = title
        session.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(session)
    return session


async def add_message(
    db: AsyncSession,
    session_id: UUID,
    role: str,
    content: str,
) -> Message:
    """Add a message to a session."""
    message = Message(
        session_id=session_id,
        role=role,
        content=content,
    )
    db.add(message)

    # Update session's updated_at and title if needed
    session = await db.get(Session, session_id)
    if session:
        session.updated_at = datetime.utcnow()
        # Auto-generate title from first user message
        if not session.title and role == "user":
            session.title = generate_title(content)

    await db.commit()
    await db.refresh(message)
    return message


async def get_session_messages(
    db: AsyncSession,
    session_id: UUID,
    limit: int = 10,
) -> list[Message]:
    """Get last N messages from a session for LLM context."""
    result = await db.execute(
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(desc(Message.created_at))
        .limit(limit)
    )
    messages = list(result.scalars().all())
    # Reverse to get chronological order
    messages.reverse()
    return messages
