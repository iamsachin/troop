"""Tests for knowledge attachment CRUD and crawl service."""

import pytest
from unittest.mock import patch, AsyncMock


# ---------------------------------------------------------------------------
# crawl service tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_crawl_url_returns_dict():
    """crawl_url returns dict with content, content_size, title keys."""
    with patch("services.crawl.AsyncWebCrawler") as MockCrawler:
        instance = AsyncMock()
        MockCrawler.return_value = instance
        instance.__aenter__ = AsyncMock(return_value=instance)
        instance.__aexit__ = AsyncMock(return_value=False)

        mock_result = AsyncMock()
        mock_result.success = True
        mock_result.markdown_v2 = AsyncMock()
        mock_result.markdown_v2.raw_markdown = "# Page Title\n\nSome content here"
        mock_result.metadata = {"title": "Page Title"}
        instance.arun.return_value = mock_result

        from services.crawl import crawl_url

        result = await crawl_url("https://example.com")
        assert "content" in result
        assert "content_size" in result
        assert "title" in result
        assert isinstance(result["content_size"], int)


@pytest.mark.asyncio
async def test_extract_file_reads_text():
    """extract_file reads text file content directly."""
    import tempfile
    import os

    fd, path = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(fd, "w") as f:
            f.write("Hello world content")
        from services.crawl import extract_file

        result = await extract_file(path)
        assert result["content"] == "Hello world content"
        assert result["content_size"] == len("Hello world content")
        assert result["title"] == os.path.basename(path)
    finally:
        os.unlink(path)


# ---------------------------------------------------------------------------
# Knowledge CRUD endpoint tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_text_attachment(client):
    """POST /api/knowledge/{personality_id} with type=text creates attachment."""
    # Create a personality first
    personality = await client.post(
        "/api/personalities/",
        json={
            "name": "TestBot",
            "provider": "openai",
            "model": "gpt-4o",
        },
    )
    pid = personality.json()["id"]

    resp = await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "My Note", "content": "Some knowledge text"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["name"] == "My Note"
    assert data["content"] == "Some knowledge text"
    assert data["content_size"] == len("Some knowledge text")


@pytest.mark.asyncio
async def test_create_url_attachment(client):
    """POST /api/knowledge/{personality_id} with type=url stores extracted content."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "UrlBot", "provider": "openai", "model": "gpt-4o"},
    )
    assert personality.status_code == 201
    pid = personality.json()["id"]

    with patch(
        "api.knowledge.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "Crawled page content",
            "content_size": 20,
            "title": "Page Title",
        },
    ):
        resp = await client.post(
            f"/api/knowledge/{pid}",
            json={
                "type": "url",
                "name": "Example Page",
                "source_url": "https://example.com",
            },
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["content"] == "Crawled page content"


@pytest.mark.asyncio
async def test_list_attachments(client):
    """GET /api/knowledge/{personality_id} returns list."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "ListBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "Note1", "content": "Content1"},
    )
    await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "Note2", "content": "Content2"},
    )

    resp = await client.get(f"/api/knowledge/{pid}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_delete_attachment(client):
    """DELETE /api/knowledge/{attachment_id} removes attachment."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "DelBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    create_resp = await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "ToDelete", "content": "bye"},
    )
    aid = create_resp.json()["id"]

    resp = await client.delete(f"/api/knowledge/{aid}")
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"

    # Verify gone
    list_resp = await client.get(f"/api/knowledge/{pid}")
    assert len(list_resp.json()) == 0


@pytest.mark.asyncio
async def test_refresh_url_attachment(client):
    """POST /api/knowledge/{attachment_id}/refresh re-crawls URL attachment."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "RefreshBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    with patch(
        "api.knowledge.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "Original content",
            "content_size": 16,
            "title": "Page",
        },
    ):
        create_resp = await client.post(
            f"/api/knowledge/{pid}",
            json={
                "type": "url",
                "name": "Refresh Page",
                "source_url": "https://example.com/refresh",
            },
        )
    aid = create_resp.json()["id"]

    with patch(
        "api.knowledge.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "Updated content!",
            "content_size": 16,
            "title": "Page Updated",
        },
    ):
        resp = await client.post(f"/api/knowledge/{aid}/refresh")
    assert resp.status_code == 200
    assert resp.json()["content"] == "Updated content!"


@pytest.mark.asyncio
async def test_personality_delete_cascades(client):
    """Personality deletion cascades to delete its knowledge attachments."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "CascadeBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "Cascade Note", "content": "will be deleted"},
    )

    # Delete personality
    await client.delete(f"/api/personalities/{pid}")

    # Attachments should be gone (endpoint returns empty or 404)
    resp = await client.get(f"/api/knowledge/{pid}")
    assert resp.status_code == 200
    assert len(resp.json()) == 0


@pytest.mark.asyncio
async def test_attachment_count_limit(client):
    """Max 10 attachments per personality returns 400 on exceed."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "LimitBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    for i in range(10):
        resp = await client.post(
            f"/api/knowledge/{pid}",
            json={"type": "text", "name": f"Note{i}", "content": f"c{i}"},
        )
        assert resp.status_code == 201

    # 11th should fail
    resp = await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "TooMany", "content": "overflow"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_content_size_limit(client):
    """Total content size limited to 100K chars per personality returns 400 on exceed."""
    personality = await client.post(
        "/api/personalities/",
        json={"name": "SizeBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = personality.json()["id"]

    # Add content that's 90K chars
    resp = await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "BigNote", "content": "x" * 90000},
    )
    assert resp.status_code == 201

    # Add content that pushes over 100K
    resp = await client.post(
        f"/api/knowledge/{pid}",
        json={"type": "text", "name": "TooMuch", "content": "y" * 15000},
    )
    assert resp.status_code == 400
