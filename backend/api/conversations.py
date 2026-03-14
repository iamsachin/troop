"""Conversation and message CRUD endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db.database import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class ConversationCreate(BaseModel):
    project_id: str


class ConversationUpdate(BaseModel):
    title: str


class ConversationResponse(BaseModel):
    id: str
    project_id: str
    title: str
    created_at: str
    updated_at: str


class MessageCreate(BaseModel):
    role: str
    content: str
    personality_id: str | None = None


class MessageUpdate(BaseModel):
    content: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    personality_id: str | None
    content: str
    created_at: str


# ---------------------------------------------------------------------------
# Conversation endpoints
# ---------------------------------------------------------------------------


@router.get("/", response_model=list[ConversationResponse])
async def list_conversations(project_id: str):
    """Return conversations for a project, ordered by updated_at DESC."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE project_id = ? ORDER BY updated_at DESC",
            (project_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.post("/", response_model=ConversationResponse, status_code=201)
async def create_conversation(data: ConversationCreate):
    """Create a new conversation."""
    cid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO conversations (id, project_id, title, created_at, updated_at)
               VALUES (?, ?, 'New Conversation', ?, ?)""",
            (cid, data.project_id, now, now),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE id = ?", (cid,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def rename_conversation(conversation_id: str, data: ConversationUpdate):
    """Rename a conversation."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        )
        existing = await cursor.fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (data.title, now, conversation_id),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation and its messages (cascade)."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id FROM conversations WHERE id = ?", (conversation_id,)
        )
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

        await db.execute(
            "DELETE FROM conversations WHERE id = ?", (conversation_id,)
        )
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Message endpoints
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Usage endpoints
# ---------------------------------------------------------------------------


@router.get("/{conversation_id}/usage")
async def get_usage(conversation_id: str):
    """Return personality usage data for a conversation, joined with personality limits."""
    db = await get_db()
    try:
        # Validate conversation exists
        cursor = await db.execute(
            "SELECT id FROM conversations WHERE id = ?", (conversation_id,)
        )
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

        cursor = await db.execute(
            """SELECT cpu.personality_id, cpu.tokens_used, cpu.messages_sent,
                      p.token_limit, p.message_limit
               FROM conversation_personality_usage cpu
               JOIN personalities p ON cpu.personality_id = p.id
               WHERE cpu.conversation_id = ?""",
            (conversation_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.delete("/{conversation_id}/usage/{personality_id}")
async def delete_usage(conversation_id: str, personality_id: str):
    """Delete usage data for a personality in a conversation (idempotent)."""
    db = await get_db()
    try:
        await db.execute(
            "DELETE FROM conversation_personality_usage WHERE conversation_id = ? AND personality_id = ?",
            (conversation_id, personality_id),
        )
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Message endpoints
# ---------------------------------------------------------------------------


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def list_messages(conversation_id: str):
    """Return all messages for a conversation, ordered by created_at ASC."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.post(
    "/{conversation_id}/messages", response_model=MessageResponse, status_code=201
)
async def create_message(conversation_id: str, data: MessageCreate):
    """Create a new message in a conversation."""
    mid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO messages (id, conversation_id, role, personality_id, content, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (mid, conversation_id, data.role, data.personality_id, data.content, now),
        )
        await db.commit()
        cursor = await db.execute("SELECT * FROM messages WHERE id = ?", (mid,))
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.patch(
    "/{conversation_id}/messages/{message_id}", response_model=MessageResponse
)
async def update_message(
    conversation_id: str, message_id: str, data: MessageUpdate
):
    """Update a user message's content."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM messages WHERE id = ? AND conversation_id = ?",
            (message_id, conversation_id),
        )
        msg = await cursor.fetchone()
        if msg is None:
            raise HTTPException(status_code=404, detail="Message not found")
        if dict(msg)["role"] != "user":
            raise HTTPException(
                status_code=400,
                detail="Only user messages can be edited",
            )
        await db.execute(
            "UPDATE messages SET content = ? WHERE id = ?",
            (data.content, message_id),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT * FROM messages WHERE id = ?", (message_id,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.delete("/{conversation_id}/messages")
async def delete_messages_after(conversation_id: str, after: str):
    """Delete all messages in a conversation created after a given timestamp."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "DELETE FROM messages WHERE conversation_id = ? AND created_at > ?",
            (conversation_id, after),
        )
        await db.commit()
        return {"status": "deleted", "count": cursor.rowcount}
    finally:
        await db.close()
