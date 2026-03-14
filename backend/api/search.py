"""Full-text search endpoint using FTS5."""

from fastapi import APIRouter, Query

from db.database import get_db

router = APIRouter()


@router.get("/search")
async def search_messages(q: str = Query(""), limit: int = Query(20, le=100)):
    """Search messages and conversation titles via FTS5.

    Returns empty list if query is empty or shorter than 2 characters.
    """
    if not q or len(q.strip()) < 2:
        return []

    # Escape FTS5 special characters by wrapping in double quotes
    escaped = '"' + q.replace('"', '""') + '"'

    db = await get_db()
    try:
        cursor = await db.execute(
            """
            SELECT
                si.conversation_id,
                si.message_id,
                si.source_type,
                snippet(search_index, 0, '<b>', '</b>', '...', 32) AS snippet,
                c.title AS conversation_title,
                rank
            FROM search_index si
            JOIN conversations c ON si.conversation_id = c.id
            WHERE search_index MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (escaped, limit),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()
