"""Schema creation on first launch."""

from db.database import get_db


async def _migrate_talkativeness_to_float(db) -> None:
    """Migrate talkativeness from INTEGER (0,1,2) to REAL (0.0-1.0)."""
    cursor = await db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='personalities'"
    )
    row = await cursor.fetchone()
    if row is None:
        return  # table doesn't exist yet, will be created with correct schema
    schema = row[0]
    if "REAL" in schema and "talkativeness" in schema:
        return  # already migrated

    # Recreate personalities table with REAL talkativeness
    await db.execute("ALTER TABLE personalities RENAME TO _personalities_old")
    await db.execute(
        """
        CREATE TABLE personalities (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            avatar_color TEXT NOT NULL DEFAULT '#6366f1',
            system_prompt_raw TEXT NOT NULL DEFAULT '',
            system_prompt_refined TEXT,
            provider TEXT NOT NULL CHECK(provider IN ('openai', 'anthropic')),
            model TEXT NOT NULL,
            talkativeness REAL NOT NULL DEFAULT 0.5 CHECK(talkativeness >= 0.0 AND talkativeness <= 1.0),
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    # Map old values: 0->0.0, 1->0.5, 2->1.0
    await db.execute(
        """
        INSERT INTO personalities
        SELECT id, name, avatar_color, system_prompt_raw, system_prompt_refined,
               provider, model,
               CASE talkativeness WHEN 0 THEN 0.0 WHEN 1 THEN 0.5 WHEN 2 THEN 1.0 ELSE 0.5 END,
               created_at, updated_at
        FROM _personalities_old
        """
    )
    await db.execute("DROP TABLE _personalities_old")

    # Also fix project_personalities if it exists
    cursor = await db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='project_personalities'"
    )
    row = await cursor.fetchone()
    if row and "INTEGER" in row[0] and "talkativeness_override" in row[0]:
        await db.execute("ALTER TABLE project_personalities RENAME TO _pp_old")
        await db.execute(
            """
            CREATE TABLE project_personalities (
                project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                talkativeness_override REAL CHECK(talkativeness_override IS NULL OR (talkativeness_override >= 0.0 AND talkativeness_override <= 1.0)),
                added_at TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (project_id, personality_id)
            )
            """
        )
        await db.execute(
            """
            INSERT INTO project_personalities
            SELECT project_id, personality_id,
                   CASE talkativeness_override WHEN 0 THEN 0.0 WHEN 1 THEN 0.5 WHEN 2 THEN 1.0 ELSE NULL END,
                   added_at
            FROM _pp_old
            """
        )
        await db.execute("DROP TABLE _pp_old")

    await db.commit()


async def init_db() -> None:
    """Create initial tables if they do not exist.

    Phase 1 schema: settings table.
    Phase 2 schema: personalities, projects, project_personalities, app_state.
    """
    db = await get_db()
    try:
        # Run migrations on existing tables first
        await _migrate_talkativeness_to_float(db)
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
                talkativeness REAL NOT NULL DEFAULT 0.5 CHECK(talkativeness >= 0.0 AND talkativeness <= 1.0),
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
                talkativeness_override REAL CHECK(talkativeness_override IS NULL OR (talkativeness_override >= 0.0 AND talkativeness_override <= 1.0)),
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
        # Phase 3 schema: conversations and messages
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                title TEXT NOT NULL DEFAULT 'New Conversation',
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                personality_id TEXT REFERENCES personalities(id) ON DELETE SET NULL,
                content TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
            ON messages(conversation_id, created_at)
            """
        )
        await db.commit()
    finally:
        await db.close()
