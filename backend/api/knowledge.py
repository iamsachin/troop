"""Knowledge attachment CRUD endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from db.database import get_db
from services.crawl import crawl_url, extract_file

router = APIRouter()

MAX_ATTACHMENTS_PER_PERSONALITY = 10
MAX_CONTENT_SIZE_PER_PERSONALITY = 100_000


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class CreateAttachmentRequest(BaseModel):
    type: str  # "text", "url", or "file"
    name: str
    content: str | None = None
    source_url: str | None = None
    file_path: str | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _get_attachment_stats(db, personality_id: str) -> tuple[int, int]:
    """Return (count, total_content_size) for a personality's attachments."""
    cursor = await db.execute(
        "SELECT COUNT(*), COALESCE(SUM(content_size), 0) FROM knowledge_attachments WHERE personality_id = ?",
        (personality_id,),
    )
    row = await cursor.fetchone()
    return (row[0], row[1])


async def _attachment_to_dict(row) -> dict:
    """Convert a DB row to an attachment dict."""
    return {
        "id": row["id"],
        "personality_id": row["personality_id"],
        "type": row["type"],
        "name": row["name"],
        "source_url": row["source_url"],
        "content": row["content"],
        "content_size": row["content_size"],
        "last_fetched_at": row["last_fetched_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/{personality_id}", status_code=201)
async def create_attachment(personality_id: str, req: CreateAttachmentRequest):
    """Create a knowledge attachment for a personality."""
    db = await get_db()
    try:
        # Check personality exists
        cursor = await db.execute(
            "SELECT id FROM personalities WHERE id = ?", (personality_id,)
        )
        if not await cursor.fetchone():
            raise HTTPException(status_code=404, detail="Personality not found")

        # Check limits
        count, total_size = await _get_attachment_stats(db, personality_id)
        if count >= MAX_ATTACHMENTS_PER_PERSONALITY:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum {MAX_ATTACHMENTS_PER_PERSONALITY} attachments per personality",
            )

        # Resolve content based on type
        if req.type == "text":
            if not req.content:
                raise HTTPException(status_code=400, detail="Content required for text type")
            content = req.content
            content_size = len(content)
            source_url = None
            last_fetched_at = None
        elif req.type == "url":
            if not req.source_url:
                raise HTTPException(status_code=400, detail="source_url required for url type")
            try:
                result = await crawl_url(req.source_url)
            except RuntimeError as e:
                raise HTTPException(status_code=400, detail=str(e))
            content = result["content"]
            content_size = result["content_size"]
            source_url = req.source_url
            last_fetched_at = datetime.now(timezone.utc).isoformat()
        elif req.type == "file":
            if not req.file_path:
                raise HTTPException(status_code=400, detail="file_path required for file type")
            try:
                result = await extract_file(req.file_path)
            except RuntimeError as e:
                raise HTTPException(status_code=400, detail=str(e))
            content = result["content"]
            content_size = result["content_size"]
            source_url = None
            last_fetched_at = None
        else:
            raise HTTPException(status_code=400, detail="Invalid type. Must be text, url, or file")

        # Check size limit
        if total_size + content_size > MAX_CONTENT_SIZE_PER_PERSONALITY:
            raise HTTPException(
                status_code=400,
                detail=f"Total content size would exceed {MAX_CONTENT_SIZE_PER_PERSONALITY} characters",
            )

        attachment_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()

        await db.execute(
            """INSERT INTO knowledge_attachments
               (id, personality_id, type, name, source_url, content, content_size, last_fetched_at, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                attachment_id,
                personality_id,
                req.type,
                req.name,
                source_url,
                content,
                content_size,
                last_fetched_at,
                now,
                now,
            ),
        )
        await db.commit()

        return {
            "id": attachment_id,
            "personality_id": personality_id,
            "type": req.type,
            "name": req.name,
            "source_url": source_url,
            "content": content,
            "content_size": content_size,
            "last_fetched_at": last_fetched_at,
            "created_at": now,
            "updated_at": now,
        }
    finally:
        await db.close()


@router.get("/{personality_id}")
async def list_attachments(personality_id: str):
    """List all knowledge attachments for a personality."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM knowledge_attachments WHERE personality_id = ? ORDER BY created_at",
            (personality_id,),
        )
        rows = await cursor.fetchall()
        return [await _attachment_to_dict(row) for row in rows]
    finally:
        await db.close()


@router.delete("/{attachment_id}")
async def delete_attachment(attachment_id: str):
    """Delete a single knowledge attachment."""
    db = await get_db()
    try:
        await db.execute(
            "DELETE FROM knowledge_attachments WHERE id = ?", (attachment_id,)
        )
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


@router.post("/{attachment_id}/refresh")
async def refresh_attachment(attachment_id: str):
    """Re-crawl a URL attachment and update its content."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM knowledge_attachments WHERE id = ?", (attachment_id,)
        )
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Attachment not found")

        if row["type"] != "url":
            raise HTTPException(status_code=400, detail="Only URL attachments can be refreshed")

        try:
            result = await crawl_url(row["source_url"])
        except RuntimeError as e:
            raise HTTPException(status_code=400, detail=str(e))

        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            """UPDATE knowledge_attachments
               SET content = ?, content_size = ?, last_fetched_at = ?, updated_at = ?
               WHERE id = ?""",
            (result["content"], result["content_size"], now, now, attachment_id),
        )
        await db.commit()

        # Fetch updated row
        cursor = await db.execute(
            "SELECT * FROM knowledge_attachments WHERE id = ?", (attachment_id,)
        )
        updated = await cursor.fetchone()
        return await _attachment_to_dict(updated)
    finally:
        await db.close()
