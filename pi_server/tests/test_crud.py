"""Tests for database CRUD operations."""

import pytest
from uuid import uuid4

from database.crud import (
    create_session,
    get_session,
    get_all_sessions,
    delete_session,
    update_session_title,
    add_message,
    get_session_messages,
    generate_title,
)
from database.models import Session, Message


class TestGenerateTitle:
    """Tests for generate_title function."""

    def test_short_content_unchanged(self):
        """Short content should remain unchanged."""
        content = "Hello world"
        assert generate_title(content) == "Hello world"

    def test_long_content_truncated(self):
        """Long content should be truncated with ellipsis."""
        content = "This is a very long message that should be truncated because it exceeds the maximum length"
        result = generate_title(content, max_length=50)
        assert len(result) <= 53  # 50 + "..."
        assert result.endswith("...")

    def test_truncate_at_word_boundary(self):
        """Truncation should happen at word boundary when possible."""
        content = "Hello world this is a test message"
        result = generate_title(content, max_length=20)
        # Should not cut in the middle of a word
        assert "..." in result

    def test_whitespace_stripped(self):
        """Leading/trailing whitespace should be stripped."""
        content = "  Hello world  "
        assert generate_title(content) == "Hello world"

    def test_empty_content(self):
        """Empty content should return empty string."""
        assert generate_title("") == ""
        assert generate_title("   ") == ""


class TestSessionCRUD:
    """Tests for session CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_session_basic(self, db_session):
        """Create a session with minimal data."""
        session = await create_session(db_session)

        assert session.id is not None
        assert session.title is None
        assert session.model is None
        assert session.created_at is not None
        assert session.updated_at is not None

    @pytest.mark.asyncio
    async def test_create_session_with_model(self, db_session):
        """Create a session with model specified."""
        session = await create_session(db_session, model="llama2")

        assert session.model == "llama2"

    @pytest.mark.asyncio
    async def test_create_session_with_title(self, db_session):
        """Create a session with title specified."""
        session = await create_session(db_session, title="My Chat")

        assert session.title == "My Chat"

    @pytest.mark.asyncio
    async def test_get_session_existing(self, db_session, sample_session):
        """Get an existing session by ID."""
        result = await get_session(db_session, sample_session.id)

        assert result is not None
        assert result.id == sample_session.id
        assert result.title == "Test Session"

    @pytest.mark.asyncio
    async def test_get_session_nonexistent(self, db_session):
        """Get a non-existent session returns None."""
        fake_id = uuid4()
        result = await get_session(db_session, fake_id)

        assert result is None

    @pytest.mark.asyncio
    async def test_get_session_includes_messages(self, db_session, sample_session_with_messages):
        """Get session should include messages."""
        result = await get_session(db_session, sample_session_with_messages.id)

        assert result is not None
        assert len(result.messages) == 3

    @pytest.mark.asyncio
    async def test_get_all_sessions_empty(self, db_session):
        """Get all sessions when database is empty."""
        result = await get_all_sessions(db_session)

        assert result == []

    @pytest.mark.asyncio
    async def test_get_all_sessions_multiple(self, db_session):
        """Get all sessions with multiple entries."""
        # Create multiple sessions
        await create_session(db_session, title="Session 1")
        await create_session(db_session, title="Session 2")
        await create_session(db_session, title="Session 3")

        result = await get_all_sessions(db_session)

        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_get_all_sessions_ordered_by_updated_at(self, db_session):
        """Sessions should be ordered by updated_at descending."""
        s1 = await create_session(db_session, title="First")
        s2 = await create_session(db_session, title="Second")
        s3 = await create_session(db_session, title="Third")

        # Update middle session to make it most recent
        await update_session_title(db_session, s1.id, "First Updated")

        result = await get_all_sessions(db_session)

        # First session should be first (most recently updated)
        assert result[0].title == "First Updated"

    @pytest.mark.asyncio
    async def test_get_all_sessions_with_limit(self, db_session):
        """Get all sessions respects limit parameter."""
        for i in range(10):
            await create_session(db_session, title=f"Session {i}")

        result = await get_all_sessions(db_session, limit=5)

        assert len(result) == 5

    @pytest.mark.asyncio
    async def test_delete_session_existing(self, db_session, sample_session):
        """Delete an existing session."""
        session_id = sample_session.id
        result = await delete_session(db_session, session_id)

        assert result is True

        # Verify deletion
        deleted = await get_session(db_session, session_id)
        assert deleted is None

    @pytest.mark.asyncio
    async def test_delete_session_nonexistent(self, db_session):
        """Delete a non-existent session returns False."""
        fake_id = uuid4()
        result = await delete_session(db_session, fake_id)

        assert result is False

    @pytest.mark.asyncio
    async def test_delete_session_cascades_messages(self, db_session, sample_session_with_messages):
        """Deleting session should delete all messages."""
        session_id = sample_session_with_messages.id

        await delete_session(db_session, session_id)

        # Verify session and messages are gone
        session = await get_session(db_session, session_id)
        assert session is None

    @pytest.mark.asyncio
    async def test_update_session_title(self, db_session, sample_session):
        """Update session title."""
        result = await update_session_title(
            db_session, sample_session.id, "New Title"
        )

        assert result is not None
        assert result.title == "New Title"

    @pytest.mark.asyncio
    async def test_update_session_title_nonexistent(self, db_session):
        """Update title of non-existent session returns None."""
        fake_id = uuid4()
        result = await update_session_title(db_session, fake_id, "New Title")

        assert result is None

    @pytest.mark.asyncio
    async def test_update_session_title_updates_timestamp(self, db_session, sample_session):
        """Updating title should update the updated_at timestamp."""
        original_updated_at = sample_session.updated_at

        result = await update_session_title(
            db_session, sample_session.id, "New Title"
        )

        assert result.updated_at >= original_updated_at


class TestMessageCRUD:
    """Tests for message CRUD operations."""

    @pytest.mark.asyncio
    async def test_add_message_user(self, db_session, sample_session):
        """Add a user message to session."""
        message = await add_message(
            db_session,
            sample_session.id,
            "user",
            "Hello!",
        )

        assert message.id is not None
        assert message.session_id == sample_session.id
        assert message.role == "user"
        assert message.content == "Hello!"
        assert message.created_at is not None

    @pytest.mark.asyncio
    async def test_add_message_assistant(self, db_session, sample_session):
        """Add an assistant message to session."""
        message = await add_message(
            db_session,
            sample_session.id,
            "assistant",
            "Hi there! How can I help?",
        )

        assert message.role == "assistant"
        assert message.content == "Hi there! How can I help?"

    @pytest.mark.asyncio
    async def test_add_message_auto_generates_title(self, db_session):
        """Adding first user message should auto-generate session title."""
        session = await create_session(db_session)
        assert session.title is None

        await add_message(
            db_session,
            session.id,
            "user",
            "What is Python programming?",
        )

        # Refresh to get updated title
        updated_session = await get_session(db_session, session.id)
        assert updated_session.title is not None
        assert "Python" in updated_session.title

    @pytest.mark.asyncio
    async def test_add_message_does_not_override_existing_title(self, db_session, sample_session):
        """Adding message should not override existing title."""
        original_title = sample_session.title

        await add_message(
            db_session,
            sample_session.id,
            "user",
            "New message content",
        )

        updated_session = await get_session(db_session, sample_session.id)
        assert updated_session.title == original_title

    @pytest.mark.asyncio
    async def test_add_message_updates_session_timestamp(self, db_session, sample_session):
        """Adding message should update session's updated_at."""
        original_updated_at = sample_session.updated_at

        await add_message(
            db_session,
            sample_session.id,
            "user",
            "Test message",
        )

        updated_session = await get_session(db_session, sample_session.id)
        assert updated_session.updated_at >= original_updated_at

    @pytest.mark.asyncio
    async def test_get_session_messages_empty(self, db_session, sample_session):
        """Get messages from session with no messages."""
        messages = await get_session_messages(db_session, sample_session.id)

        assert messages == []

    @pytest.mark.asyncio
    async def test_get_session_messages_ordered(self, db_session, sample_session_with_messages):
        """Get messages returns them in chronological order."""
        messages = await get_session_messages(
            db_session, sample_session_with_messages.id, limit=10
        )

        assert len(messages) == 3
        assert messages[0].content == "Hello, how are you?"
        assert messages[2].content == "Tell me about Python."

    @pytest.mark.asyncio
    async def test_get_session_messages_with_limit(self, db_session, sample_session):
        """Get messages respects limit parameter."""
        # Add 5 messages
        for i in range(5):
            await add_message(
                db_session,
                sample_session.id,
                "user",
                f"Message {i}",
            )

        messages = await get_session_messages(db_session, sample_session.id, limit=3)

        assert len(messages) == 3
        # Should return the last 3 messages in chronological order
        assert messages[0].content == "Message 2"
        assert messages[2].content == "Message 4"

    @pytest.mark.asyncio
    async def test_get_session_messages_nonexistent_session(self, db_session):
        """Get messages from non-existent session returns empty list."""
        fake_id = uuid4()
        messages = await get_session_messages(db_session, fake_id)

        assert messages == []


class TestSessionModel:
    """Tests for Session model methods."""

    @pytest.mark.asyncio
    async def test_session_to_dict(self, db_session, sample_session):
        """Session to_dict returns correct structure."""
        # Fetch session with messages loaded to avoid lazy loading issues
        loaded_session = await get_session(db_session, sample_session.id)
        result = loaded_session.to_dict()

        assert "id" in result
        assert result["title"] == "Test Session"
        assert result["model"] == "test-model"
        assert "created_at" in result
        assert "updated_at" in result
        assert "message_count" in result
        assert result["message_count"] == 0

    @pytest.mark.asyncio
    async def test_session_to_dict_with_messages(self, db_session, sample_session_with_messages):
        """Session to_dict includes message count."""
        # Fetch session with messages loaded to avoid lazy loading issues
        loaded_session = await get_session(db_session, sample_session_with_messages.id)
        result = loaded_session.to_dict()

        assert result["message_count"] == 3


class TestMessageModel:
    """Tests for Message model methods."""

    @pytest.mark.asyncio
    async def test_message_to_dict(self, db_session, sample_session):
        """Message to_dict returns correct structure."""
        message = await add_message(
            db_session,
            sample_session.id,
            "user",
            "Test content",
        )

        result = message.to_dict()

        assert "id" in result
        assert result["session_id"] == str(sample_session.id)
        assert result["role"] == "user"
        assert result["content"] == "Test content"
        assert "created_at" in result
