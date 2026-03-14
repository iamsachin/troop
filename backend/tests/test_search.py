"""Tests for FTS5 search, triggers, and conversation export."""

import pytest

from db.database import get_db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _setup_searchable_conversation(client, title="Test Chat", messages=None):
    """Create a project, conversation, and messages for search testing."""
    proj = await client.post("/api/projects/", json={"name": "Search Project"})
    project_id = proj.json()["id"]

    conv = await client.post(
        "/api/conversations/", json={"project_id": project_id}
    )
    conv_id = conv.json()["id"]

    # Rename conversation to given title
    await client.patch(
        f"/api/conversations/{conv_id}", json={"title": title}
    )

    if messages is None:
        messages = [
            {"role": "user", "content": "Tell me about quantum computing"},
            {"role": "assistant", "content": "Quantum computing uses qubits"},
        ]

    msg_ids = []
    for msg in messages:
        resp = await client.post(
            f"/api/conversations/{conv_id}/messages", json=msg
        )
        msg_ids.append(resp.json()["id"])

    return conv_id, project_id, msg_ids


# ---------------------------------------------------------------------------
# FTS5 sync tests (trigger-based)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_fts_sync_insert(client):
    """Inserting a message makes it searchable via FTS5."""
    conv_id, _, msg_ids = await _setup_searchable_conversation(client)

    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM search_index WHERE search_index MATCH ?",
            ('"quantum computing"',),
        )
        rows = await cursor.fetchall()
        assert len(rows) >= 1
        # Should find at least the user message about quantum computing
        contents = [dict(r)["content"] for r in rows]
        assert any("quantum" in c.lower() for c in contents)
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_fts_sync_update(client):
    """Updating a message content updates FTS5 index."""
    conv_id, _, msg_ids = await _setup_searchable_conversation(
        client,
        messages=[{"role": "user", "content": "Original searchable text"}],
    )

    # Update the message
    await client.patch(
        f"/api/conversations/{conv_id}/messages/{msg_ids[0]}",
        json={"content": "Replacement unique xylophone text"},
    )

    db = await get_db()
    try:
        # Old content should not be found
        cursor = await db.execute(
            "SELECT * FROM search_index WHERE search_index MATCH ?",
            ('"Original searchable"',),
        )
        rows = await cursor.fetchall()
        assert len(rows) == 0

        # New content should be found
        cursor = await db.execute(
            "SELECT * FROM search_index WHERE search_index MATCH ?",
            ('"xylophone"',),
        )
        rows = await cursor.fetchall()
        assert len(rows) == 1
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_fts_sync_delete(client):
    """Deleting a message removes it from FTS5 index."""
    conv_id, _, msg_ids = await _setup_searchable_conversation(
        client,
        messages=[{"role": "user", "content": "Unique dinosaur message"}],
    )

    # Verify it's in FTS first
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM search_index WHERE search_index MATCH ?",
            ('"dinosaur"',),
        )
        rows = await cursor.fetchall()
        assert len(rows) == 1
    finally:
        await db.close()

    # Delete messages after a very early timestamp to remove all
    await client.delete(
        f"/api/conversations/{conv_id}/messages",
        params={"after": "2000-01-01T00:00:00"},
    )

    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM search_index WHERE search_index MATCH ?",
            ('"dinosaur"',),
        )
        rows = await cursor.fetchall()
        assert len(rows) == 0
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Search endpoint tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_returns_results(client):
    """Search query returns matching messages with snippets."""
    await _setup_searchable_conversation(
        client,
        messages=[
            {"role": "user", "content": "Tell me about photosynthesis"},
            {"role": "assistant", "content": "Photosynthesis converts sunlight"},
        ],
    )

    resp = await client.get("/api/search?q=photosynthesis")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    # Each result should have expected fields
    result = data[0]
    assert "conversation_id" in result
    assert "snippet" in result
    assert "conversation_title" in result


@pytest.mark.asyncio
async def test_search_special_chars(client):
    """Search with quotes/punctuation does not crash."""
    await _setup_searchable_conversation(client)

    # These should not cause SQL errors
    for query in ['"hello"', "it's", "foo & bar", "test (parens)", "a*b"]:
        resp = await client.get(f"/api/search?q={query}")
        assert resp.status_code == 200


@pytest.mark.asyncio
async def test_search_min_length(client):
    """Search with fewer than 2 chars returns empty list."""
    resp = await client.get("/api/search?q=a")
    assert resp.status_code == 200
    assert resp.json() == []

    resp = await client.get("/api/search?q=")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_search_conversation_titles(client):
    """Search matches conversation titles too."""
    await _setup_searchable_conversation(
        client,
        title="Astrophysics Discussion",
        messages=[{"role": "user", "content": "Hello there"}],
    )

    resp = await client.get("/api/search?q=astrophysics")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    # Should find a title match
    assert any(r.get("source_type") == "title" for r in data)


# ---------------------------------------------------------------------------
# Export endpoint tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_export_conversation(client):
    """Export returns valid markdown with headers and message content."""
    conv_id, _, _ = await _setup_searchable_conversation(
        client,
        title="My Chat Export",
        messages=[
            {"role": "user", "content": "What is AI?"},
            {"role": "assistant", "content": "AI stands for Artificial Intelligence."},
        ],
    )

    resp = await client.get(f"/api/conversations/{conv_id}/export")
    assert resp.status_code == 200
    assert "text/markdown" in resp.headers.get("content-type", "")

    text = resp.text
    assert "# My Chat Export" in text
    assert "What is AI?" in text
    assert "AI stands for Artificial Intelligence." in text
    assert "---" in text


@pytest.mark.asyncio
async def test_export_conversation_not_found(client):
    """Export returns 404 for missing conversation."""
    resp = await client.get("/api/conversations/nonexistent999/export")
    assert resp.status_code == 404
