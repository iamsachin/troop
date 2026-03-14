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


# ---------------------------------------------------------------------------
# Usage endpoint tests
# ---------------------------------------------------------------------------


async def _create_conversation_with_personality(client):
    """Helper: create a project, conversation, and personality. Return IDs."""
    proj = await client.post("/api/projects/", json={"name": "Usage Test"})
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    pers = await client.post(
        "/api/personalities/",
        json={
            "name": "Usage Bot",
            "provider": "openai",
            "model": "gpt-4o-mini",
        },
    )
    pers_id = pers.json()["id"]

    return conv_id, pers_id


async def _seed_usage(client, conv_id: str, pers_id: str):
    """Helper: insert a usage row directly via the database."""
    from db.database import get_db

    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO conversation_personality_usage
               (conversation_id, personality_id, tokens_used, messages_sent)
               VALUES (?, ?, 150, 5)""",
            (conv_id, pers_id),
        )
        await db.commit()
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_get_usage_empty(client):
    """GET /{conversation_id}/usage returns empty list when no usage rows exist."""
    conv_id, _ = await _create_conversation_with_personality(client)

    resp = await client.get(f"/api/conversations/{conv_id}/usage")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_usage_with_data(client):
    """GET /{conversation_id}/usage returns usage rows with limits from personalities table."""
    conv_id, pers_id = await _create_conversation_with_personality(client)
    await _seed_usage(client, conv_id, pers_id)

    resp = await client.get(f"/api/conversations/{conv_id}/usage")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    row = data[0]
    assert row["personality_id"] == pers_id
    assert row["tokens_used"] == 150
    assert row["messages_sent"] == 5
    assert "token_limit" in row
    assert "message_limit" in row


@pytest.mark.asyncio
async def test_delete_usage(client):
    """DELETE /{conversation_id}/usage/{personality_id} removes the usage row."""
    conv_id, pers_id = await _create_conversation_with_personality(client)
    await _seed_usage(client, conv_id, pers_id)

    resp = await client.delete(f"/api/conversations/{conv_id}/usage/{pers_id}")
    assert resp.status_code == 200

    # Verify it's gone
    get_resp = await client.get(f"/api/conversations/{conv_id}/usage")
    assert get_resp.json() == []


@pytest.mark.asyncio
async def test_delete_usage_idempotent(client):
    """DELETE /{conversation_id}/usage/{personality_id} returns 200 even if no row exists."""
    conv_id, pers_id = await _create_conversation_with_personality(client)

    resp = await client.delete(f"/api/conversations/{conv_id}/usage/{pers_id}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_usage_nonexistent_conversation(client):
    """GET /{conversation_id}/usage returns 404 for non-existent conversation."""
    resp = await client.get("/api/conversations/nonexistent123/usage")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Message mutation endpoint tests (Phase 6)
# ---------------------------------------------------------------------------


async def _create_conv_with_messages(client):
    """Helper: create project, conversation, and a user + assistant message."""
    proj = await client.post("/api/projects/", json={"name": "Edit Test"})
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    user_msg = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Original content"},
    )
    user_msg_id = user_msg.json()["id"]

    # Create a personality for assistant message
    pers = await client.post(
        "/api/personalities/",
        json={
            "name": "Test Bot",
            "provider": "openai",
            "model": "gpt-4o-mini",
        },
    )
    pers_id = pers.json()["id"]

    asst_msg = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={
            "role": "assistant",
            "content": "Bot reply",
            "personality_id": pers_id,
        },
    )
    asst_msg_id = asst_msg.json()["id"]

    return conv_id, user_msg_id, asst_msg_id


@pytest.mark.asyncio
async def test_update_message(client):
    """PATCH user message returns 200 with updated content."""
    conv_id, user_msg_id, _ = await _create_conv_with_messages(client)

    resp = await client.patch(
        f"/api/conversations/{conv_id}/messages/{user_msg_id}",
        json={"content": "Updated content"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["content"] == "Updated content"
    assert data["id"] == user_msg_id


@pytest.mark.asyncio
async def test_update_assistant_message_rejected(client):
    """PATCH assistant message returns 400."""
    conv_id, _, asst_msg_id = await _create_conv_with_messages(client)

    resp = await client.patch(
        f"/api/conversations/{conv_id}/messages/{asst_msg_id}",
        json={"content": "Should fail"},
    )
    assert resp.status_code == 400
    assert "user messages" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_update_message_not_found(client):
    """PATCH nonexistent message returns 404."""
    conv_id, _, _ = await _create_conv_with_messages(client)

    resp = await client.patch(
        f"/api/conversations/{conv_id}/messages/nonexistent999",
        json={"content": "Should fail"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_messages_after(client):
    """DELETE removes only messages after timestamp, keeps earlier ones."""
    proj = await client.post("/api/projects/", json={"name": "Delete Test"})
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    # Create three messages
    msg1 = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "First"},
    )
    msg2 = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "assistant", "content": "Second"},
    )
    msg3 = await client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Third"},
    )

    # Delete after msg1's timestamp (should remove msg2 and msg3)
    after_ts = msg1.json()["created_at"]
    resp = await client.delete(
        f"/api/conversations/{conv_id}/messages",
        params={"after": after_ts},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "deleted"
    assert data["count"] >= 2  # msg2 and msg3

    # Verify only msg1 remains
    list_resp = await client.get(f"/api/conversations/{conv_id}/messages")
    remaining = list_resp.json()
    assert len(remaining) == 1
    assert remaining[0]["content"] == "First"
