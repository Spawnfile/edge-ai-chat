"""Database module for session persistence."""

from .connection import get_db, init_db, close_db, is_db_available
from .models import Session, Message
from .crud import (
    create_session,
    get_session,
    get_all_sessions,
    delete_session,
    update_session_title,
    add_message,
    get_session_messages,
)

__all__ = [
    "get_db",
    "init_db",
    "close_db",
    "is_db_available",
    "Session",
    "Message",
    "create_session",
    "get_session",
    "get_all_sessions",
    "delete_session",
    "update_session_title",
    "add_message",
    "get_session_messages",
]
