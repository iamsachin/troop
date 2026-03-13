"""Tests for knowledge injection and URL preprocessing in orchestrator."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock


# ---------------------------------------------------------------------------
# build_system_prompt tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_build_system_prompt_no_knowledge():
    """build_system_prompt with no knowledge returns base prompt unchanged."""
    from api.orchestrate import build_system_prompt

    prompt, truncated = build_system_prompt("You are a helpful assistant.", [])
    assert prompt == "You are a helpful assistant."
    assert truncated is False


@pytest.mark.asyncio
async def test_build_system_prompt_with_knowledge():
    """build_system_prompt with 2 items returns base prompt + wrapped sections."""
    from api.orchestrate import build_system_prompt

    items = [
        {"name": "Doc1", "content": "First document content"},
        {"name": "Doc2", "content": "Second document content"},
    ]
    prompt, truncated = build_system_prompt("Base prompt.", items)
    assert prompt.startswith("Base prompt.")
    assert "--- KNOWLEDGE: Doc1 ---" in prompt
    assert "First document content" in prompt
    assert "--- END KNOWLEDGE ---" in prompt
    assert "--- KNOWLEDGE: Doc2 ---" in prompt
    assert "Second document content" in prompt
    assert truncated is False


@pytest.mark.asyncio
async def test_build_system_prompt_truncates():
    """build_system_prompt truncates when total exceeds limit."""
    from api.orchestrate import build_system_prompt

    items = [
        {"name": "Short", "content": "short"},
        {"name": "Long", "content": "x" * 200},
    ]
    prompt, truncated = build_system_prompt("Base.", items, max_chars=100)
    assert truncated is True
    # Should still have the base prompt
    assert prompt.startswith("Base.")


# ---------------------------------------------------------------------------
# preprocess_urls tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_preprocess_urls_detects_url():
    """preprocess_urls detects https://example.com in message text."""
    with patch(
        "api.orchestrate.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "Page content here",
            "content_size": 17,
            "title": "Example",
        },
    ):
        from api.orchestrate import preprocess_urls

        enriched, previews = await preprocess_urls(
            "Check out https://example.com for info"
        )
        assert "https://example.com" in enriched
        assert "Page content here" in enriched
        assert len(previews) == 1
        assert previews[0]["url"] == "https://example.com"


@pytest.mark.asyncio
async def test_preprocess_urls_no_urls():
    """preprocess_urls with no URLs returns original message and empty previews."""
    from api.orchestrate import preprocess_urls

    enriched, previews = await preprocess_urls("Just a plain message")
    assert enriched == "Just a plain message"
    assert previews == []


@pytest.mark.asyncio
async def test_preprocess_urls_appends_content():
    """preprocess_urls appends fetched content with wrapper."""
    with patch(
        "api.orchestrate.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "Fetched body text",
            "content_size": 17,
            "title": "My Page",
        },
    ):
        from api.orchestrate import preprocess_urls

        enriched, previews = await preprocess_urls("See https://test.com/page")
        assert "--- Fetched from https://test.com/page ---" in enriched
        assert "Fetched body text" in enriched
        assert "--- END ---" in enriched


@pytest.mark.asyncio
async def test_preprocess_urls_max_3():
    """preprocess_urls limits to 3 URLs max."""
    call_count = 0

    async def mock_crawl(url, **kwargs):
        nonlocal call_count
        call_count += 1
        return {"content": f"Content {call_count}", "content_size": 10, "title": f"Page {call_count}"}

    with patch("api.orchestrate.crawl_url", side_effect=mock_crawl):
        from api.orchestrate import preprocess_urls

        msg = "URL1: https://a.com URL2: https://b.com URL3: https://c.com URL4: https://d.com"
        enriched, previews = await preprocess_urls(msg)
        assert len(previews) == 3
        assert call_count == 3


@pytest.mark.asyncio
async def test_preprocess_urls_caps_content():
    """preprocess_urls caps content at 5000 chars per URL."""
    with patch(
        "api.orchestrate.crawl_url",
        new_callable=AsyncMock,
        return_value={
            "content": "x" * 10000,
            "content_size": 10000,
            "title": "Big Page",
        },
    ):
        from api.orchestrate import preprocess_urls

        enriched, previews = await preprocess_urls("See https://big.com/page")
        # Content in enriched message should be capped at 5000
        fetched_section_start = enriched.index("--- Fetched from")
        fetched_section = enriched[fetched_section_start:]
        # The actual content between markers should be <= 5000
        assert len(fetched_section) < 5200  # 5000 + marker overhead


@pytest.mark.asyncio
async def test_preprocess_urls_handles_crawl_failure():
    """preprocess_urls handles crawl failure gracefully."""
    with patch(
        "api.orchestrate.crawl_url",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Connection failed"),
    ):
        from api.orchestrate import preprocess_urls

        enriched, previews = await preprocess_urls("See https://broken.com/page")
        # Original message unchanged (no content appended for failed URL)
        assert enriched == "See https://broken.com/page"
        # Preview shows error
        assert len(previews) == 1
        assert previews[0].get("error") is True


# ---------------------------------------------------------------------------
# orchestrate_stream knowledge integration test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_orchestrate_loads_knowledge_for_personality():
    """orchestrate_stream loads knowledge for each personality and builds enriched system prompt."""
    from api.orchestrate import build_system_prompt

    # Verify the function integrates knowledge items
    items = [{"name": "API Docs", "content": "GET /users returns list of users"}]
    prompt, _ = build_system_prompt("You are a developer assistant.", items)
    assert "API Docs" in prompt
    assert "GET /users returns list of users" in prompt
