"""Tests for project CRUD and personality assignment endpoints."""

import pytest


# ---------------------------------------------------------------------------
# Project CRUD
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_project(client):
    """POST /api/projects/ creates a project and returns 201."""
    resp = await client.post("/api/projects/", json={"name": "My Project"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Project"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_list_projects(client):
    """GET /api/projects/ returns list of all projects."""
    await client.post("/api/projects/", json={"name": "Project A"})
    await client.post("/api/projects/", json={"name": "Project B"})
    resp = await client.get("/api/projects/")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_get_project(client):
    """GET /api/projects/{id} returns single project."""
    create_resp = await client.post("/api/projects/", json={"name": "Test"})
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/projects/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test"


@pytest.mark.asyncio
async def test_get_project_not_found(client):
    """GET /api/projects/{id} returns 404 for missing id."""
    resp = await client.get("/api/projects/nonexistent")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_project(client):
    """PUT /api/projects/{id} updates project name."""
    create_resp = await client.post("/api/projects/", json={"name": "Original"})
    pid = create_resp.json()["id"]
    resp = await client.put(f"/api/projects/{pid}", json={"name": "Updated"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated"


@pytest.mark.asyncio
async def test_update_project_not_found(client):
    """PUT /api/projects/{id} returns 404 for missing id."""
    resp = await client.put("/api/projects/nonexistent", json={"name": "Nope"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_project(client):
    """DELETE /api/projects/{id} removes project."""
    create_resp = await client.post("/api/projects/", json={"name": "ToDelete"})
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/projects/{pid}")
    assert resp.status_code == 200
    # Verify gone
    get_resp = await client.get(f"/api/projects/{pid}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_project_not_found(client):
    """DELETE /api/projects/{id} returns 404 for missing id."""
    resp = await client.delete("/api/projects/nonexistent")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Personality assignment
# ---------------------------------------------------------------------------


async def _create_project_and_personality(client):
    """Helper: create a project and a personality, return their IDs."""
    proj_resp = await client.post("/api/projects/", json={"name": "Test Project"})
    proj_id = proj_resp.json()["id"]
    pers_resp = await client.post(
        "/api/personalities/",
        json={"name": "Test Bot", "provider": "openai", "model": "gpt-4o"},
    )
    pers_id = pers_resp.json()["id"]
    return proj_id, pers_id


@pytest.mark.asyncio
async def test_assign_personality_to_project(client):
    """POST /api/projects/{id}/personalities assigns personality."""
    proj_id, pers_id = await _create_project_and_personality(client)
    resp = await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_assign_personality_with_override(client):
    """POST /api/projects/{id}/personalities with talkativeness_override."""
    proj_id, pers_id = await _create_project_and_personality(client)
    resp = await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id, "talkativeness_override": 0},
    )
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_list_project_personalities(client):
    """GET /api/projects/{id}/personalities returns assigned personalities with full data."""
    proj_id, pers_id = await _create_project_and_personality(client)
    await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    resp = await client.get(f"/api/projects/{proj_id}/personalities")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == pers_id
    assert data[0]["name"] == "Test Bot"
    assert "talkativeness_override" in data[0]
    assert "added_at" in data[0]


@pytest.mark.asyncio
async def test_update_talkativeness_override(client):
    """PUT /api/projects/{id}/personalities/{pid} updates override."""
    proj_id, pers_id = await _create_project_and_personality(client)
    await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    resp = await client.put(
        f"/api/projects/{proj_id}/personalities/{pers_id}",
        json={"talkativeness_override": 0.8},
    )
    assert resp.status_code == 200
    # Verify via list
    list_resp = await client.get(f"/api/projects/{proj_id}/personalities")
    assert list_resp.json()[0]["talkativeness_override"] == 0.8


@pytest.mark.asyncio
async def test_remove_personality_from_project(client):
    """DELETE /api/projects/{id}/personalities/{pid} removes assignment."""
    proj_id, pers_id = await _create_project_and_personality(client)
    await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    resp = await client.delete(f"/api/projects/{proj_id}/personalities/{pers_id}")
    assert resp.status_code == 200
    # Verify removed
    list_resp = await client.get(f"/api/projects/{proj_id}/personalities")
    assert len(list_resp.json()) == 0


@pytest.mark.asyncio
async def test_cascade_delete_project_removes_assignments(client):
    """Deleting a project cascades to remove junction entries."""
    proj_id, pers_id = await _create_project_and_personality(client)
    await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    # Delete the project
    await client.delete(f"/api/projects/{proj_id}")
    # Personality should still exist
    pers_resp = await client.get(f"/api/personalities/{pers_id}")
    assert pers_resp.status_code == 200


@pytest.mark.asyncio
async def test_cascade_delete_personality_removes_assignments(client):
    """Deleting a personality cascades to remove junction entries."""
    proj_id, pers_id = await _create_project_and_personality(client)
    await client.post(
        f"/api/projects/{proj_id}/personalities",
        json={"personality_id": pers_id},
    )
    # Delete the personality
    await client.delete(f"/api/personalities/{pers_id}")
    # Project should still exist, but with no personalities
    list_resp = await client.get(f"/api/projects/{proj_id}/personalities")
    assert len(list_resp.json()) == 0


# ---------------------------------------------------------------------------
# App state
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_app_state_put_and_get(client):
    """PUT and GET /api/app-state/{key} for persisting state."""
    resp = await client.put(
        "/api/app-state/current_project_id",
        json={"value": "abc123"},
    )
    assert resp.status_code == 200
    get_resp = await client.get("/api/app-state/current_project_id")
    assert get_resp.status_code == 200
    assert get_resp.json()["value"] == "abc123"


@pytest.mark.asyncio
async def test_app_state_get_not_found(client):
    """GET /api/app-state/{key} returns 404 if not set."""
    resp = await client.get("/api/app-state/nonexistent")
    assert resp.status_code == 404
