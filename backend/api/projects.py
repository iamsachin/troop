"""Project CRUD and personality assignment endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db.database import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class ProjectCreate(BaseModel):
    name: str


class ProjectUpdate(BaseModel):
    name: str | None = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str


class AssignPersonalityRequest(BaseModel):
    personality_id: str
    talkativeness_override: float | None = None


class UpdateAssignmentRequest(BaseModel):
    talkativeness_override: float | None = None


class TogglePersonalityRequest(BaseModel):
    enabled: bool


class ProjectPersonalityResponse(BaseModel):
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
    talkativeness_override: float | None
    enabled: int
    added_at: str


# ---------------------------------------------------------------------------
# Project CRUD
# ---------------------------------------------------------------------------


@router.get("/", response_model=list[ProjectResponse])
async def list_projects():
    """Return all projects."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM projects ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.post("/", response_model=ProjectResponse, status_code=201)
async def create_project(data: ProjectCreate):
    """Create a new project."""
    pid = uuid.uuid4().hex
    now = datetime.now(timezone.utc).isoformat()
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (pid, data.name, now, now),
        )
        await db.commit()
        cursor = await db.execute("SELECT * FROM projects WHERE id = ?", (pid,))
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str):
    """Get a single project by id."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return dict(row)
    finally:
        await db.close()


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, data: ProjectUpdate):
    """Update a project."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        )
        existing = await cursor.fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Project not found")

        updates = data.model_dump(exclude_none=True)
        if not updates:
            return dict(existing)

        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [project_id]

        await db.execute(
            f"UPDATE projects SET {set_clause} WHERE id = ?",
            values,
        )
        await db.commit()

        cursor = await db.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        )
        row = await cursor.fetchone()
        return dict(row)
    finally:
        await db.close()


@router.delete("/{project_id}")
async def delete_project(project_id: str):
    """Delete a project by id. Cascades to remove assignments."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id FROM projects WHERE id = ?", (project_id,)
        )
        if await cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Project not found")

        await db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Personality assignment endpoints
# ---------------------------------------------------------------------------


@router.post("/{project_id}/personalities", status_code=201)
async def assign_personality(project_id: str, data: AssignPersonalityRequest):
    """Assign a personality to a project."""
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO project_personalities
               (project_id, personality_id, talkativeness_override)
               VALUES (?, ?, ?)""",
            (project_id, data.personality_id, data.talkativeness_override),
        )
        await db.commit()
        return {"status": "assigned"}
    finally:
        await db.close()


@router.get(
    "/{project_id}/personalities",
    response_model=list[ProjectPersonalityResponse],
)
async def list_project_personalities(project_id: str):
    """List personalities assigned to a project with full personality data."""
    db = await get_db()
    try:
        cursor = await db.execute(
            """SELECT p.*, pp.talkativeness_override, pp.enabled, pp.added_at
               FROM personalities p
               JOIN project_personalities pp ON p.id = pp.personality_id
               WHERE pp.project_id = ?
               ORDER BY pp.added_at DESC""",
            (project_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.put("/{project_id}/personalities/{personality_id}")
async def update_assignment(
    project_id: str,
    personality_id: str,
    data: UpdateAssignmentRequest,
):
    """Update talkativeness_override for an assignment."""
    db = await get_db()
    try:
        await db.execute(
            """UPDATE project_personalities
               SET talkativeness_override = ?
               WHERE project_id = ? AND personality_id = ?""",
            (data.talkativeness_override, project_id, personality_id),
        )
        await db.commit()
        return {"status": "updated"}
    finally:
        await db.close()


@router.delete("/{project_id}/personalities/{personality_id}")
async def remove_personality(project_id: str, personality_id: str):
    """Remove a personality assignment from a project."""
    db = await get_db()
    try:
        await db.execute(
            """DELETE FROM project_personalities
               WHERE project_id = ? AND personality_id = ?""",
            (project_id, personality_id),
        )
        await db.commit()
        return {"status": "removed"}
    finally:
        await db.close()


@router.put("/{project_id}/personalities/{personality_id}/toggle")
async def toggle_personality(
    project_id: str,
    personality_id: str,
    data: TogglePersonalityRequest,
):
    """Toggle a personality on/off within a project."""
    db = await get_db()
    try:
        enabled_val = 1 if data.enabled else 0
        await db.execute(
            """UPDATE project_personalities SET enabled = ?
               WHERE project_id = ? AND personality_id = ?""",
            (enabled_val, project_id, personality_id),
        )
        await db.commit()
        return {"status": "updated", "enabled": data.enabled}
    finally:
        await db.close()
