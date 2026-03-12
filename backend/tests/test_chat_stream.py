"""Tests for SSE streaming chat endpoint."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, patch
import json

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

CHAT_REQUEST_BASE = {
    "conversation_id": "conv123",
    "message_content": "Hello",
    "personality_id": "pers123",
    "provider": "openai",
    "model": "gpt-4o-mini",
    "system_prompt": "You are helpful.",
    "api_key": "sk-test-key",
    "history": [{"role": "user", "content": "Hello"}],
}


def make_openai_sse_lines():
    """Canned OpenAI SSE response lines."""
    return [
        'data: {"choices":[{"delta":{"content":"Hello"}}]}',
        'data: {"choices":[{"delta":{"content":" world"}}]}',
        "data: [DONE]",
    ]


def make_anthropic_sse_lines():
    """Canned Anthropic SSE response lines."""
    return [
        'event: content_block_delta',
        'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Hi"}}',
        'event: content_block_delta',
        'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":" there"}}',
        'event: message_stop',
        'data: {"type":"message_stop"}',
    ]


class FakeStreamResponse:
    """Mock httpx streaming response with aiter_lines."""

    def __init__(self, lines: list[str]):
        self._lines = lines

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


class FakeAsyncClient:
    """Mock httpx.AsyncClient that returns FakeStreamResponse from stream()."""

    def __init__(self, lines: list[str]):
        self._lines = lines

    def stream(self, *args, **kwargs):
        return FakeStreamResponse(self._lines)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


def patch_httpx(lines):
    """Patch httpx.AsyncClient to return canned SSE lines."""
    def make_client(**kwargs):
        return FakeAsyncClient(lines)
    return patch("api.chat.httpx.AsyncClient", side_effect=make_client)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_stream_openai_returns_sse(client):
    """POST /api/chat/stream with OpenAI config yields SSE delta events."""
    with patch_httpx(make_openai_sse_lines()):
        resp = await client.post("/api/chat/stream", json=CHAT_REQUEST_BASE)

    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")

    lines = [l for l in resp.text.strip().split("\n\n") if l.startswith("data:")]
    assert len(lines) >= 2  # at least delta + done

    # Check delta events
    first_event = json.loads(lines[0].removeprefix("data: "))
    assert first_event["type"] == "delta"
    assert "text" in first_event

    # Check done event
    last_event = json.loads(lines[-1].removeprefix("data: "))
    assert last_event["type"] == "done"


@pytest.mark.asyncio
async def test_stream_anthropic_returns_sse(client):
    """POST /api/chat/stream with Anthropic config yields SSE delta events."""
    req = {**CHAT_REQUEST_BASE, "provider": "anthropic", "model": "claude-haiku-4-5-20251001"}

    with patch_httpx(make_anthropic_sse_lines()):
        resp = await client.post("/api/chat/stream", json=req)

    assert resp.status_code == 200
    lines = [l for l in resp.text.strip().split("\n\n") if l.startswith("data:")]
    assert len(lines) >= 2

    first_event = json.loads(lines[0].removeprefix("data: "))
    assert first_event["type"] == "delta"
    assert "text" in first_event

    last_event = json.loads(lines[-1].removeprefix("data: "))
    assert last_event["type"] == "done"


@pytest.mark.asyncio
async def test_stream_unknown_provider_returns_error(client):
    """POST /api/chat/stream with unknown provider returns SSE error event."""
    req = {**CHAT_REQUEST_BASE, "provider": "xyz"}
    resp = await client.post("/api/chat/stream", json=req)

    assert resp.status_code == 200
    lines = [l for l in resp.text.strip().split("\n\n") if l.startswith("data:")]
    assert len(lines) >= 1

    event = json.loads(lines[0].removeprefix("data: "))
    assert event["type"] == "error"
    assert "xyz" in event["message"]


@pytest.mark.asyncio
async def test_stream_content_type_headers(client):
    """Endpoint returns correct SSE headers."""
    with patch_httpx(make_openai_sse_lines()):
        resp = await client.post("/api/chat/stream", json=CHAT_REQUEST_BASE)

    assert "text/event-stream" in resp.headers.get("content-type", "")
    assert resp.headers.get("cache-control") == "no-cache"
