"""App state endpoints -- for persisting UI state like current_project_id."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db.database import get_db

router = APIRouter()


class AppStateValue(BaseModel):
    value: str


@router.get("/{key}")
async def get_state(key: str):
    """Get an app state value by key."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT value FROM app_state WHERE key = ?", (key,)
        )
        row = await cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Key not found: {key}")
        return {"key": key, "value": row["value"]}
    finally:
        await db.close()


@router.put("/{key}")
async def put_state(key: str, data: AppStateValue):
    """Set an app state value (upsert)."""
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO app_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, data.value),
        )
        await db.commit()
        return {"key": key, "value": data.value}
    finally:
        await db.close()
