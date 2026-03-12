"""Tests for personality CRUD endpoints."""

import pytest


@pytest.mark.asyncio
async def test_create_personality(client):
    """POST /api/personalities creates a personality and returns 201."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": "Helpful Coder",
            "provider": "openai",
            "model": "gpt-4o",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Helpful Coder"
    assert data["provider"] == "openai"
    assert data["model"] == "gpt-4o"
    assert data["avatar_color"] == "#6366f1"  # default
    assert data["system_prompt_raw"] == ""  # default
    assert data["system_prompt_refined"] is None
    assert data["talkativeness"] == 0.5  # default
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_personality_all_fields(client):
    """POST /api/personalities with all fields set."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": "Creative Writer",
            "avatar_color": "#ef4444",
            "system_prompt_raw": "You are a creative writer.",
            "system_prompt_refined": "You are a creative fiction writer.",
            "provider": "anthropic",
            "model": "claude-sonnet-4-20250514",
            "talkativeness": 0.8,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Creative Writer"
    assert data["avatar_color"] == "#ef4444"
    assert data["system_prompt_raw"] == "You are a creative writer."
    assert data["system_prompt_refined"] == "You are a creative fiction writer."
    assert data["provider"] == "anthropic"
    assert data["talkativeness"] == 0.8


@pytest.mark.asyncio
async def test_list_personalities(client):
    """GET /api/personalities returns list ordered by created_at DESC."""
    # Create two personalities
    await client.post(
        "/api/personalities/",
        json={"name": "First", "provider": "openai", "model": "gpt-4o"},
    )
    await client.post(
        "/api/personalities/",
        json={"name": "Second", "provider": "openai", "model": "gpt-4o"},
    )
    resp = await client.get("/api/personalities/")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    # Most recent first
    assert data[0]["name"] == "Second"
    assert data[1]["name"] == "First"


@pytest.mark.asyncio
async def test_get_personality(client):
    """GET /api/personalities/{id} returns single personality."""
    create_resp = await client.post(
        "/api/personalities/",
        json={"name": "Test", "provider": "openai", "model": "gpt-4o"},
    )
    pid = create_resp.json()["id"]
    resp = await client.get(f"/api/personalities/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test"


@pytest.mark.asyncio
async def test_get_personality_not_found(client):
    """GET /api/personalities/{id} returns 404 for missing id."""
    resp = await client.get("/api/personalities/nonexistent")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_personality(client):
    """PUT /api/personalities/{id} updates fields."""
    create_resp = await client.post(
        "/api/personalities/",
        json={"name": "Original", "provider": "openai", "model": "gpt-4o"},
    )
    pid = create_resp.json()["id"]
    resp = await client.put(
        f"/api/personalities/{pid}",
        json={"name": "Updated", "talkativeness": 0},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Updated"
    assert data["talkativeness"] == 0
    # Provider should remain unchanged
    assert data["provider"] == "openai"


@pytest.mark.asyncio
async def test_update_personality_not_found(client):
    """PUT /api/personalities/{id} returns 404 for missing id."""
    resp = await client.put(
        "/api/personalities/nonexistent",
        json={"name": "Nope"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_personality(client):
    """DELETE /api/personalities/{id} removes personality."""
    create_resp = await client.post(
        "/api/personalities/",
        json={"name": "ToDelete", "provider": "openai", "model": "gpt-4o"},
    )
    pid = create_resp.json()["id"]
    resp = await client.delete(f"/api/personalities/{pid}")
    assert resp.status_code == 200
    # Verify gone
    get_resp = await client.get(f"/api/personalities/{pid}")
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_personality_not_found(client):
    """DELETE /api/personalities/{id} returns 404 for missing id."""
    resp = await client.delete("/api/personalities/nonexistent")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_missing_name(client):
    """POST /api/personalities with missing name returns 422."""
    resp = await client.post(
        "/api/personalities/",
        json={"provider": "openai", "model": "gpt-4o"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_invalid_provider(client):
    """POST /api/personalities with invalid provider returns 422."""
    resp = await client.post(
        "/api/personalities/",
        json={"name": "Test", "provider": "google", "model": "gemini"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_invalid_talkativeness(client):
    """POST /api/personalities with invalid talkativeness returns 422."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": "Test",
            "provider": "openai",
            "model": "gpt-4o",
            "talkativeness": 5,
        },
    )
    assert resp.status_code == 422
