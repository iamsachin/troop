"""Tests for conversation and message CRUD endpoints."""

import pytest


@pytest.mark.asyncio
async def test_create_conversation(client):
    """POST /api/conversations creates a conversation."""
    # First create a project to reference
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    resp = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["project_id"] == project_id
    assert data["title"] == "New Conversation"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_list_conversations(client):
    """GET /api/conversations?project_id=X returns conversations ordered by updated_at desc."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    # Create two conversations
    await client.post("/api/conversations/", json={"project_id": project_id})
    await client.post("/api/conversations/", json={"project_id": project_id})

    resp = await client.get(f"/api/conversations/?project_id={project_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    # Ordered by updated_at desc
    assert data[0]["updated_at"] >= data[1]["updated_at"]


@pytest.mark.asyncio
async def test_rename_conversation(client):
    """PATCH /api/conversations/{id} renames conversation."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    created = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = created.json()["id"]

    resp = await client.patch(
        f"/api/conversations/{conv_id}", json={"title": "Renamed Chat"}
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Renamed Chat"


@pytest.mark.asyncio
async def test_delete_conversation(client):
    """DELETE /api/conversations/{id} deletes conversation."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    created = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = created.json()["id"]

    resp = await client.delete(f"/api/conversations/{conv_id}")
    assert resp.status_code == 200

    # Verify it's gone
    list_resp = await client.get(f"/api/conversations/?project_id={project_id}")
    assert len(list_resp.json()) == 0


@pytest.mark.asyncio
async def test_create_message(client):
    """POST /api/conversations/{id}/messages creates a message."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    resp = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Hello, world!"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["role"] == "user"
    assert data["content"] == "Hello, world!"
    assert data["conversation_id"] == conv_id
    assert data["personality_id"] is None
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_message_with_personality(client):
    """Messages can have personality_id (for assistant messages)."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    # Create a real personality to reference
    pers = await client.post(
        "/api/personalities/",
        json={
            "name": "Test Bot",
            "provider": "openai",
            "model": "gpt-4o-mini",
        },
    )
    personality_id = pers.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    resp = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={
            "role": "assistant",
            "content": "Hi there!",
            "personality_id": personality_id,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["personality_id"] == personality_id


@pytest.mark.asyncio
async def test_list_messages(client):
    """GET /api/conversations/{id}/messages returns messages ordered by created_at asc."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    # Create messages
    await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "First message"},
    )
    await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "assistant", "content": "Second message"},
    )

    resp = await client.get(f"/api/conversations/{conv_id}/messages")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["content"] == "First message"
    assert data[1]["content"] == "Second message"
    # Ordered by created_at asc
    assert data[0]["created_at"] <= data[1]["created_at"]


@pytest.mark.asyncio
async def test_cascade_delete_messages(client):
    """After DELETE conversation, messages are also deleted."""
    proj = await client.post(
        "/api/projects/", json={"name": "Test Project"}
    )
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Will be deleted"},
    )

    # Delete conversation
    await client.delete(f"/api/conversations/{conv_id}")

    # Messages endpoint should return empty (conversation gone)
    resp = await client.get(f"/api/conversations/{conv_id}/messages")
    assert resp.status_code == 200
    assert resp.json() == []
