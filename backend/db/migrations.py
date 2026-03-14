"""Schema creation on first launch."""

from db.database import get_db


async def _column_exists(db, table: str, column: str) -> bool:
    """Check if a column exists in a table."""
    cursor = await db.execute(f"PRAGMA table_info({table})")
    rows = await cursor.fetchall()
    return any(row[1] == column for row in rows)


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


async def _migrate_sensitivity_to_relevancy(db) -> None:
    """Rename sensitivity column to relevancy and invert existing values.

    Old sensitivity: higher = responds more (lower threshold).
    New relevancy: higher = higher threshold = responds less.
    Conversion: relevancy = 1.0 - sensitivity.
    """
    has_sensitivity = await _column_exists(db, "personalities", "sensitivity")
    has_relevancy = await _column_exists(db, "personalities", "relevancy")

    if has_sensitivity and not has_relevancy:
        await db.execute(
            "ALTER TABLE personalities RENAME COLUMN sensitivity TO relevancy"
        )
        await db.execute(
            "UPDATE personalities SET relevancy = 1.0 - relevancy"
        )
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
        await _migrate_sensitivity_to_relevancy(db)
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
                relevancy REAL NOT NULL DEFAULT 0.5 CHECK(relevancy >= 0.0 AND relevancy <= 1.0),
                token_limit INTEGER DEFAULT NULL,
                message_limit INTEGER DEFAULT NULL,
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
                enabled INTEGER NOT NULL DEFAULT 1,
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
        # Phase 4 schema: orchestration columns and tables
        # Add new columns to personalities if they don't exist
        if not await _column_exists(db, "personalities", "relevancy"):
            await db.execute(
                "ALTER TABLE personalities ADD COLUMN relevancy REAL NOT NULL DEFAULT 0.5"
            )
        if not await _column_exists(db, "personalities", "token_limit"):
            await db.execute(
                "ALTER TABLE personalities ADD COLUMN token_limit INTEGER DEFAULT NULL"
            )
        if not await _column_exists(db, "personalities", "message_limit"):
            await db.execute(
                "ALTER TABLE personalities ADD COLUMN message_limit INTEGER DEFAULT NULL"
            )
        # Add enabled column to project_personalities
        if not await _column_exists(db, "project_personalities", "enabled"):
            await db.execute(
                "ALTER TABLE project_personalities ADD COLUMN enabled INTEGER NOT NULL DEFAULT 1"
            )
        # Conversation-personality usage tracking
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS conversation_personality_usage (
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                tokens_used INTEGER NOT NULL DEFAULT 0,
                messages_sent INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                PRIMARY KEY (conversation_id, personality_id)
            )
            """
        )
        # Personality activity log
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS personality_activity_log (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                event_type TEXT NOT NULL,
                detail TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_activity_log_conv_pers
            ON personality_activity_log(conversation_id, personality_id, created_at)
            """
        )
        # Phase 5 schema: knowledge attachments and MCP servers
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS knowledge_attachments (
                id TEXT PRIMARY KEY,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                type TEXT NOT NULL CHECK(type IN ('file', 'url', 'text')),
                name TEXT NOT NULL,
                source_url TEXT,
                content TEXT NOT NULL,
                content_size INTEGER NOT NULL DEFAULT 0,
                last_fetched_at TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_knowledge_personality
            ON knowledge_attachments(personality_id)
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS mcp_servers (
                id TEXT PRIMARY KEY,
                personality_id TEXT NOT NULL REFERENCES personalities(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                command TEXT NOT NULL,
                args TEXT NOT NULL DEFAULT '[]',
                env TEXT NOT NULL DEFAULT '{}',
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        await db.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_mcp_personality
            ON mcp_servers(personality_id)
            """
        )
        # Phase 6 schema: FTS5 full-text search index
        await db.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
                content,
                conversation_id UNINDEXED,
                message_id UNINDEXED,
                source_type UNINDEXED
            )
            """
        )
        # FTS5 triggers for messages
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS messages_fts_insert
            AFTER INSERT ON messages
            BEGIN
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                VALUES (NEW.content, NEW.conversation_id, NEW.id, 'message');
            END
            """
        )
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS messages_fts_delete
            AFTER DELETE ON messages
            BEGIN
                DELETE FROM search_index
                WHERE message_id = OLD.id AND source_type = 'message';
            END
            """
        )
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS messages_fts_update
            AFTER UPDATE OF content ON messages
            BEGIN
                DELETE FROM search_index
                WHERE message_id = OLD.id AND source_type = 'message';
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                VALUES (NEW.content, NEW.conversation_id, NEW.id, 'message');
            END
            """
        )
        # FTS5 triggers for conversations (title search)
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS conversations_fts_insert
            AFTER INSERT ON conversations
            BEGIN
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                VALUES (NEW.title, NEW.id, '', 'title');
            END
            """
        )
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS conversations_fts_update
            AFTER UPDATE OF title ON conversations
            BEGIN
                DELETE FROM search_index
                WHERE conversation_id = OLD.id AND source_type = 'title';
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                VALUES (NEW.title, NEW.id, '', 'title');
            END
            """
        )
        await db.execute(
            """
            CREATE TRIGGER IF NOT EXISTS conversations_fts_delete
            BEFORE DELETE ON conversations
            BEGIN
                DELETE FROM search_index
                WHERE conversation_id = OLD.id;
            END
            """
        )
        # Backfill existing data into FTS5 index (skip if already populated)
        cursor = await db.execute("SELECT COUNT(*) FROM search_index")
        count_row = await cursor.fetchone()
        if count_row[0] == 0:
            await db.execute(
                """
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                SELECT content, conversation_id, id, 'message' FROM messages
                """
            )
            await db.execute(
                """
                INSERT INTO search_index(content, conversation_id, message_id, source_type)
                SELECT title, id, '', 'title' FROM conversations
                """
            )
        await db.commit()
    finally:
        await db.close()
