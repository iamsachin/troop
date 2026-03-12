"""Tests for SSE streaming chat endpoint."""

from unittest.mock import AsyncMock, MagicMock, patch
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
    chunks = [
        'data: {"choices":[{"delta":{"content":"Hello"}}]}',
        'data: {"choices":[{"delta":{"content":" world"}}]}',
        "data: [DONE]",
    ]
    return chunks


def make_anthropic_sse_lines():
    """Canned Anthropic SSE response lines."""
    chunks = [
        'event: content_block_delta',
        'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Hi"}}',
        'event: content_block_delta',
        'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":" there"}}',
        'event: message_stop',
        'data: {"type":"message_stop"}',
    ]
    return chunks


class FakeAsyncByteStream:
    """Mock async byte stream for httpx streaming responses."""

    def __init__(self, lines: list[str]):
        self._lines = lines

    async def __aiter__(self):
        for line in self._lines:
            yield (line + "\n").encode()

    async def aclose(self):
        pass


class FakeStreamResponse:
    """Mock httpx streaming response."""

    def __init__(self, lines: list[str], status_code: int = 200):
        self.status_code = status_code
        self.stream = FakeAsyncByteStream(lines)
        self.headers = {"content-type": "text/event-stream"}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    def __init__(self, lines: list[str], status_code: int = 200):
        self.status_code = status_code
        self._lines = lines
        self.headers = {"content-type": "text/event-stream"}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_stream_openai_returns_sse(client):
    """POST /api/chat/stream with OpenAI config yields SSE delta events."""
    fake_resp = FakeStreamResponse(make_openai_sse_lines())

    with patch("api.chat.httpx.AsyncClient") as MockClient:
        mock_instance = AsyncMock()
        mock_instance.stream.return_value = fake_resp
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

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
    fake_resp = FakeStreamResponse(make_anthropic_sse_lines())

    with patch("api.chat.httpx.AsyncClient") as MockClient:
        mock_instance = AsyncMock()
        mock_instance.stream.return_value = fake_resp
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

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
    fake_resp = FakeStreamResponse(make_openai_sse_lines())

    with patch("api.chat.httpx.AsyncClient") as MockClient:
        mock_instance = AsyncMock()
        mock_instance.stream.return_value = fake_resp
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

        resp = await client.post("/api/chat/stream", json=CHAT_REQUEST_BASE)

    assert "text/event-stream" in resp.headers.get("content-type", "")
    assert resp.headers.get("cache-control") == "no-cache"
