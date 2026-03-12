"""Schema creation on first launch."""

from db.database import get_db


async def init_db() -> None:
    """Create initial tables if they do not exist.

    Phase 1 schema: settings table.
    Phase 2 schema: personalities, projects, project_personalities, app_state.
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
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS personalities (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                avatar_color TEXT NOT NULL DEFAULT '#6366f1',
                system_prompt_raw TEXT NOT NULL DEFAULT '',
                system_prompt_refined TEXT,
                provider TEXT NOT NULL CHECK(provider IN ('openai', 'anthropic')),
                model TEXT NOT NULL,
                talkativeness INTEGER NOT NULL DEFAULT 1 CHECK(talkativeness IN (0, 1, 2)),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS project_personalities (
                project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                talkativeness_override INTEGER CHECK(talkativeness_override IS NULL OR talkativeness_override IN (0, 1, 2)),
                added_at TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (project_id, personality_id)
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS app_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        await db.commit()
    finally:
        await db.close()
