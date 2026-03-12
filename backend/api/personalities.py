"""Personality CRUD endpoints."""

import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db.database import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class PersonalityCreate(BaseModel):
    name: str
    avatar_color: str = "#6366f1"
    system_prompt_raw: str = ""
    system_prompt_refined: str | None = None
    provider: Literal["openai", "anthropic"]
    model: str
    talkativeness: float = Field(default=0.5, ge=0.0, le=1.0)
    sensitivity: float = Field(default=0.5, ge=0.0, le=1.0)
    token_limit: int | None = None
    message_limit: int | None = None


class PersonalityUpdate(BaseModel):
    name: str | None = None
    avatar_color: str | None = None
    system_prompt_raw: str | None = None
    system_prompt_refined: str | None = None
    provider: Literal["openai", "anthropic"] | None = None
    model: str | None = None
    talkativeness: float | None = Field(default=None, ge=0.0, le=1.0)
    sensitivity: float | None = Field(default=None, ge=0.0, le=1.0)
    token_limit: int | None = None
    message_limit: int | None = None


class PersonalityResponse(BaseModel):
    id: str
    name: str
    avatar_color: str
    system_prompt_raw: str
    system_prompt_refined: str | None
    provider: str
    model: str
    talkativeness: float
    sensitivity: float
    token_limit: int | None
    message_limit: int | None
    created_at: str
    updated_at: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/", response_model=list[PersonalityResponse])
async def list_personalities():
    """Return all personalities ordered by created_at DESC."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM personalities ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.post("/", response_model=PersonalityResponse, status_code=201)
async def create_personality(data: PersonalityCreate):
    """Create a new personality."""
    pid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO personalities
               (id, name, avatar_color, system_prompt_raw, system_prompt_refined,
                provider, model, talkativeness, sensitivity, token_limit, message_limit,
                created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                pid,
                data.name,
                data.avatar_color,
                data.system_prompt_raw,
                data.system_prompt_refined,
                data.provider,
                data.model,
                data.talkativeness,
                data.sensitivity,
                data.token_limit,
                data.message_limit,
                now,
                now,
            ),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT * FROM personalities WHERE id = ?", (pid,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.get("/{personality_id}", response_model=PersonalityResponse)
async def get_personality(personality_id: str):
    """Get a single personality by id."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM personalities WHERE id = ?", (personality_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Personality not found")
        return dict(row)
    finally:
        await db.close()


@router.put("/{personality_id}", response_model=PersonalityResponse)
async def update_personality(personality_id: str, data: PersonalityUpdate):
    """Update an existing personality (partial update)."""
    db = await get_db()
    try:
        # Check exists
        cursor = await db.execute(
            "SELECT * FROM personalities WHERE id = ?", (personality_id,)
        )
        existing = await cursor.fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Personality not found")

        # Build SET clause from non-None fields
        updates = data.model_dump(exclude_none=True)
        if not updates:
            return dict(existing)

        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [personality_id]

        await db.execute(
            f"UPDATE personalities SET {set_clause} WHERE id = ?",
            values,
        )
        await db.commit()

        cursor = await db.execute(
            "SELECT * FROM personalities WHERE id = ?", (personality_id,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.delete("/{personality_id}")
async def delete_personality(personality_id: str):
    """Delete a personality by id."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id FROM personalities WHERE id = ?", (personality_id,)
        )
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Personality not found")

        await db.execute(
            "DELETE FROM personalities WHERE id = ?", (personality_id,)
        )
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()
