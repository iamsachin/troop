"""SQLite database connection with WAL mode."""

import os

import aiosqlite

DB_PATH = os.path.join(os.path.expanduser("~"), ".troop", "troop.db")


async def get_db() -> aiosqlite.Connection:
    """Open an aiosqlite connection with WAL mode and foreign keys enabled."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    db.row_factory = aiosqlite.Row
    return db
