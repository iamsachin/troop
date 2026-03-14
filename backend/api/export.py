"""Conversation export as markdown."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse

from db.database import get_db

router = APIRouter()


@router.get("/{conversation_id}/export")
async def export_conversation(conversation_id: str):
    """Export a conversation as a markdown document."""
    db = await get_db()
    try:
        # Fetch conversation
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        )
        conv = await cursor.fetchone()
        if conv is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conv = dict(conv)

        # Fetch messages ordered by created_at ASC
        cursor = await db.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
        )
        messages = [dict(row) for row in await cursor.fetchall()]

        # Build personality name lookup for assistant messages
        personality_ids = {
            m["personality_id"]
            for m in messages
            if m.get("personality_id")
        }
        personality_names = {}
        for pid in personality_ids:
            cursor = await db.execute(
                "SELECT name FROM personalities WHERE id = ?", (pid,)
            )
            row = await cursor.fetchone()
            if row:
                personality_names[pid] = dict(row)["name"]

        # Format as markdown
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            f"# {conv['title']}",
            f"*Exported: {now}*",
            "",
            "---",
            "",
        ]

        for msg in messages:
            if msg["role"] == "user":
                speaker = "You"
            else:
                speaker = personality_names.get(
                    msg.get("personality_id"), "Assistant"
                )
            lines.append(f"### {speaker}")
            lines.append("")
            lines.append(msg["content"])
            lines.append("")
            lines.append("---")
            lines.append("")

        md_text = "\n".join(lines)
        return PlainTextResponse(content=md_text, media_type="text/markdown")
    finally:
        await db.close()
