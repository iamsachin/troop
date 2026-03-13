"""MCP server configuration CRUD endpoints."""

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db.database import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class McpConfigCreate(BaseModel):
    name: str
    command: str
    args: list[str] = []
    env: dict[str, str] = {}
    enabled: bool = True


class McpConfigUpdate(BaseModel):
    name: str | None = None
    command: str | None = None
    args: list[str] | None = None
    env: dict[str, str] | None = None
    enabled: bool | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _row_to_dict(row) -> dict:
    """Convert a database row to a config dict with parsed JSON fields."""
    return {
        "id": row["id"],
        "personality_id": row["personality_id"],
        "name": row["name"],
        "command": row["command"],
        "args": json.loads(row["args"]),
        "env": json.loads(row["env"]),
        "enabled": bool(row["enabled"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/{personality_id}", status_code=201)
async def create_mcp_config(personality_id: str, body: McpConfigCreate):
    """Create an MCP server configuration for a personality."""
    db = await get_db()
    try:
        config_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            """INSERT INTO mcp_servers (id, personality_id, name, command, args, env, enabled, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                config_id,
                personality_id,
                body.name,
                body.command,
                json.dumps(body.args),
                json.dumps(body.env),
                1 if body.enabled else 0,
                now,
                now,
            ),
        )
        await db.commit()

        cursor = await db.execute(
            "SELECT * FROM mcp_servers WHERE id = ?", (config_id,)
        )
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


@router.get("/{personality_id}")
async def list_mcp_configs(personality_id: str):
    """List all MCP server configurations for a personality."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM mcp_servers WHERE personality_id = ? ORDER BY created_at",
            (personality_id,),
        )
        rows = await cursor.fetchall()
        return [_row_to_dict(row) for row in rows]
    finally:
        await db.close()


@router.put("/{config_id}")
async def update_mcp_config(config_id: str, body: McpConfigUpdate):
    """Update an MCP server configuration."""
    db = await get_db()
    try:
        # Check config exists
        cursor = await db.execute(
            "SELECT * FROM mcp_servers WHERE id = ?", (config_id,)
        )
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="MCP config not found")

        # Build update fields
        updates = {}
        if body.name is not None:
            updates["name"] = body.name
        if body.command is not None:
            updates["command"] = body.command
        if body.args is not None:
            updates["args"] = json.dumps(body.args)
        if body.env is not None:
            updates["env"] = json.dumps(body.env)
        if body.enabled is not None:
            updates["enabled"] = 1 if body.enabled else 0

        if updates:
            updates["updated_at"] = datetime.now(timezone.utc).isoformat()
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values()) + [config_id]
            await db.execute(
                f"UPDATE mcp_servers SET {set_clause} WHERE id = ?", values
            )
            await db.commit()

        cursor = await db.execute(
            "SELECT * FROM mcp_servers WHERE id = ?", (config_id,)
        )
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


@router.delete("/{config_id}")
async def delete_mcp_config(config_id: str):
    """Delete an MCP server configuration."""
    db = await get_db()
    try:
        await db.execute("DELETE FROM mcp_servers WHERE id = ?", (config_id,))
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()
