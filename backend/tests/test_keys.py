"""Tests for API key validation endpoints."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def _make_mock_response(status_code: int, json_data: dict):
    """Create a mock httpx response with sync .json() and .headers."""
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
async def test_validate_openai_invalid_key(client):
    """POST with a fake OpenAI key should return valid=false."""
    mock_resp = _make_mock_response(401, {
        "error": {"message": "Incorrect API key provided"}
    })

    with patch("api.keys.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("get", mock_resp)

        resp = await client.post(
            "/api/keys/validate",
            json={"provider": "openai", "key": "sk-fake-invalid-key"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is False
    assert "Incorrect API key" in data["error"]


@pytest.mark.asyncio
async def test_validate_anthropic_invalid_key(client):
    """POST with a fake Anthropic key should return valid=false."""
    mock_resp = _make_mock_response(401, {
        "error": {"message": "Invalid API key"}
    })

    with patch("api.keys.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("post", mock_resp)

        resp = await client.post(
            "/api/keys/validate",
            json={"provider": "anthropic", "key": "sk-ant-fake-invalid"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is False
    assert "Invalid API key" in data["error"]


@pytest.mark.asyncio
async def test_validate_missing_provider(client):
    """POST without provider field should return 422."""
    resp = await client.post(
        "/api/keys/validate",
        json={"key": "sk-some-key"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_validate_openai_valid_key(client):
    """POST with a valid OpenAI key should return valid=true."""
    mock_resp = _make_mock_response(200, {"data": []})

    with patch("api.keys.httpx.AsyncClient") as MockClient:
        MockClient.return_value = _make_mock_client("get", mock_resp)

        resp = await client.post(
            "/api/keys/validate",
            json={"provider": "openai", "key": "sk-valid-key-123"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is True
    assert data["error"] is None


@pytest.mark.asyncio
async def test_validate_unknown_provider(client):
    """POST with unknown provider should return valid=false with error."""
    resp = await client.post(
        "/api/keys/validate",
        json={"provider": "google", "key": "some-key"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is False
    assert "Unknown provider" in data["error"]
