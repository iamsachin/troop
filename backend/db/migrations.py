"""Schema creation on first launch."""

from db.database import get_db


async def init_db() -> None:
    """Create initial tables if they do not exist.

    Phase 1 schema: settings table only.
    Future phases will add more tables here.
    """
    db = await get_db()
    try:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT DEFAULT (datetime('now'))
            )
            """
        )
        await db.commit()
    finally:
        await db.close()
