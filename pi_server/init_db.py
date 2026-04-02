#!/usr/bin/env python3
"""
Database initialization script.

Creates all tables in the PostgreSQL database.

Prerequisites:
1. Install PostgreSQL on Pi:
   sudo apt update
   sudo apt install postgresql postgresql-contrib
   sudo systemctl enable postgresql
   sudo systemctl start postgresql

2. Create database and user:
   sudo -u postgres psql
   CREATE USER edgeai WITH PASSWORD 'edgeai';
   CREATE DATABASE edge_ai_chat OWNER edgeai;
   GRANT ALL PRIVILEGES ON DATABASE edge_ai_chat TO edgeai;
   \\q

3. Configure .env:
   DATABASE_URL=postgresql+asyncpg://edgeai:edgeai@localhost:5432/edge_ai_chat

4. Run this script:
   python init_db.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from database.connection import Base, init_db, close_db, _engine
from database.models import Session, Message  # noqa: F401 - needed for table creation
from shared.config import get_config


async def create_tables():
    """Create all database tables."""
    config = get_config()

    if not config.DATABASE_URL:
        print("Error: DATABASE_URL not configured in .env")
        print("Please add: DATABASE_URL=postgresql+asyncpg://edgeai:edgeai@localhost:5432/edge_ai_chat")
        return False

    print(f"Connecting to database...")
    success = await init_db()

    if not success:
        print("Failed to connect to database")
        return False

    try:
        # Create tables
        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        print("Tables created successfully!")

        # Verify tables
        async with _engine.begin() as conn:
            result = await conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            )
            tables = [row[0] for row in result.fetchall()]
            print(f"Existing tables: {', '.join(tables)}")

        return True

    except Exception as e:
        print(f"Error creating tables: {e}")
        return False

    finally:
        await close_db()


async def drop_tables():
    """Drop all database tables (use with caution!)."""
    print("Dropping all tables...")

    success = await init_db()
    if not success:
        return False

    try:
        async with _engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        print("All tables dropped!")
        return True

    except Exception as e:
        print(f"Error dropping tables: {e}")
        return False

    finally:
        await close_db()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--drop":
        confirm = input("This will DELETE all data. Type 'yes' to confirm: ")
        if confirm.lower() == "yes":
            asyncio.run(drop_tables())
        else:
            print("Aborted.")
    else:
        asyncio.run(create_tables())
