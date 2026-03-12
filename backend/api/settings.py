"""Settings CRUD endpoint for app-wide configuration."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db.database import get_db

router = APIRouter()


class SettingUpdate(BaseModel):
    value: str


class SettingResponse(BaseModel):
    key: str
    value: str
    updated_at: str | None = None


@router.get("/{key}", response_model=SettingResponse)
async def get_setting(key: str):
    """Get a setting by key."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT key, value, updated_at FROM settings WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Setting not found")
        return dict(row)
    finally:
        await db.close()


@router.put("/{key}", response_model=SettingResponse)
async def put_setting(key: str, data: SettingUpdate):
    """Create or update a setting."""
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            """INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
               ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
            (key, data.value, now),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT key, value, updated_at FROM settings WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()
