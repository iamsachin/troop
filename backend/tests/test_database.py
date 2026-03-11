"""Tests for database initialization and WAL mode."""

import pytest

import db.database as database_module
from db.migrations import init_db


@pytest.mark.asyncio
async def test_init_db_creates_settings_table():
    """init_db should create the settings table."""
    await init_db()
    db = await database_module.get_db()
    try:
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='settings'"
        )
        row = await cursor.fetchone()
        assert row is not None
        assert row["name"] == "settings"
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_wal_mode_enabled():
    """Database should use WAL journal mode."""
    db = await database_module.get_db()
    try:
        cursor = await db.execute("PRAGMA journal_mode")
        row = await cursor.fetchone()
        assert row[0] == "wal"
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_foreign_keys_enabled():
    """Database should have foreign keys enabled."""
    db = await database_module.get_db()
    try:
        cursor = await db.execute("PRAGMA foreign_keys")
        row = await cursor.fetchone()
        assert row[0] == 1
    finally:
        await db.close()
