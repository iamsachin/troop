"""Tests for prompt refinement endpoint."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _make_mock_response(status_code: int, json_data: dict):
    """Create a mock httpx response."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = {"content-type": "application/json"}
    resp.json.return_value = json_data
    return resp


def _make_mock_client(method: str, response):
    """Create a mock async httpx client context manager."""
    mock_instance = AsyncMock()
    setattr(mock_instance, method, AsyncMock(return_value=response))
    mock_instance.__aenter__ = AsyncMock(return_value=mock_instance)
    mock_instance.__aexit__ = AsyncMock(return_value=False)
    return mock_instance


@pytest.mark.asyncio
async def test_refine_openai(client):
    """POST /api/refine/ with OpenAI provider returns refined prompt."""
    mock_resp = _make_mock_response(200, {
        "choices": [{"message": {"content": "Refined: You are a helpful assistant."}}],
    })

    with patch("api.refine.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("post", mock_resp)
        resp = await client.post(
            "/api/refine/",
            json={
                "raw_prompt": "be helpful",
                "provider": "openai",
                "api_key": "sk-test",
            },
        )

    assert resp.status_code == 200
    assert resp.json()["refined_prompt"] == "Refined: You are a helpful assistant."


@pytest.mark.asyncio
async def test_refine_anthropic(client):
    """POST /api/refine/ with Anthropic provider returns refined prompt."""
    mock_resp = _make_mock_response(200, {
        "content": [{"text": "Refined: You are a creative writer."}],
    })

    with patch("api.refine.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("post", mock_resp)
        resp = await client.post(
            "/api/refine/",
            json={
                "raw_prompt": "be creative",
                "provider": "anthropic",
                "api_key": "sk-ant-test",
            },
        )

    assert resp.status_code == 200
    assert resp.json()["refined_prompt"] == "Refined: You are a creative writer."


@pytest.mark.asyncio
async def test_refine_empty_prompt(client):
    """POST /api/refine/ with empty raw_prompt returns 400."""
    resp = await client.post(
        "/api/refine/",
        json={
            "raw_prompt": "",
            "provider": "openai",
            "api_key": "sk-test",
        },
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_refine_whitespace_only_prompt(client):
    """POST /api/refine/ with whitespace-only raw_prompt returns 400."""
    resp = await client.post(
        "/api/refine/",
        json={
            "raw_prompt": "   ",
            "provider": "openai",
            "api_key": "sk-test",
        },
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_refine_provider_api_failure(client):
    """POST /api/refine/ returns 502 if provider API call fails."""
    mock_resp = _make_mock_response(500, {"error": {"message": "Internal error"}})

    with patch("api.refine.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("post", mock_resp)
        resp = await client.post(
            "/api/refine/",
            json={
                "raw_prompt": "be helpful",
                "provider": "openai",
                "api_key": "sk-test",
            },
        )

    assert resp.status_code == 502
