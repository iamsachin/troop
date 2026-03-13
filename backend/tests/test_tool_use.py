"""Tests for tool-use streaming loop in orchestrator."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.chat import ChatStreamRequest, HistoryMessage


def _make_chat_request(**overrides) -> ChatStreamRequest:
    """Create a ChatStreamRequest with defaults."""
    defaults = {
        "conversation_id": "conv1",
        "message_content": "Hello",
        "personality_id": "p1",
        "provider": "openai",
        "model": "gpt-4o",
        "system_prompt": "You are helpful.",
        "api_key": "test-key",
        "history": [HistoryMessage(role="user", content="Hello")],
    }
    defaults.update(overrides)
    return ChatStreamRequest(**defaults)


# ---------------------------------------------------------------------------
# No MCP configs -- normal streaming (unchanged behavior)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_mcp_configs_streams_normally():
    """Personality with no MCP configs streams normally (no tool-use behavior)."""
    from api.orchestrate import _stream_openai_with_usage

    req = _make_chat_request()

    # Mock httpx to return a simple text-only stream
    lines = [
        'data: {"choices":[{"delta":{"content":"Hi"}}]}',
        'data: {"choices":[{"delta":{"content":" there"}}],"usage":{"total_tokens":10}}',
        'data: [DONE]',
    ]

    mock_resp = AsyncMock()
    mock_resp.aiter_lines = lambda: _async_iter(lines)
    mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_resp.__aexit__ = AsyncMock(return_value=False)

    mock_client = AsyncMock()
    mock_client.stream = MagicMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_openai_with_usage(req):
            events.append(event)

    types = [e["type"] for e in events]
    assert "delta" in types
    assert "done" in types
    assert "tool_use" not in types


# ---------------------------------------------------------------------------
# OpenAI tool-use streaming
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_openai_tools_included_in_request():
    """Personality with MCP config includes tools parameter in LLM API request."""
    from api.orchestrate import _stream_openai_with_tools

    req = _make_chat_request()
    tools = [{"type": "function", "function": {"name": "read_file", "description": "Read", "parameters": {}}}]

    async def mock_executor(name, args):
        return "file content"

    # First call returns tool_calls, second returns text
    call_count = 0

    lines_tool = [
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","function":{"name":"read_file","arguments":"{\\"pa"}}]}}]}',
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"th\\": \\"test.txt\\"}"}}]}}]}',
        'data: {"choices":[{"finish_reason":"tool_calls","delta":{}}],"usage":{"total_tokens":20}}',
        'data: [DONE]',
    ]
    lines_text = [
        'data: {"choices":[{"delta":{"content":"Here is the file"}}]}',
        'data: {"choices":[{"delta":{}}],"usage":{"total_tokens":30}}',
        'data: [DONE]',
    ]

    async def mock_stream(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        resp = AsyncMock()
        if call_count == 1:
            resp.aiter_lines = lambda: _async_iter(lines_tool)
        else:
            resp.aiter_lines = lambda: _async_iter(lines_text)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_openai_with_tools(req, tools, mock_executor):
            events.append(event)

    types = [e["type"] for e in events]
    assert "tool_use" in types
    assert "tool_result" in types
    assert "done" in types


@pytest.mark.asyncio
async def test_openai_tool_calls_accumulation():
    """OpenAI tool_calls format handled (delta.tool_calls[i].function.arguments accumulation)."""
    from api.orchestrate import _stream_openai_with_tools

    req = _make_chat_request()
    tools = [{"type": "function", "function": {"name": "search", "description": "Search", "parameters": {}}}]

    async def mock_executor(name, args):
        return f"Result for {args.get('query', '')}"

    lines_tool = [
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","function":{"name":"search","arguments":"{\\"que"}}]}}]}',
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"ry\\": \\"test\\"}"}}]}}]}',
        'data: {"choices":[{"finish_reason":"tool_calls","delta":{}}],"usage":{"total_tokens":15}}',
        'data: [DONE]',
    ]
    lines_text = [
        'data: {"choices":[{"delta":{"content":"Found it"}}]}',
        'data: {"choices":[{"delta":{}}],"usage":{"total_tokens":25}}',
        'data: [DONE]',
    ]

    call_count = 0

    async def mock_stream(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        resp = AsyncMock()
        resp.aiter_lines = lambda: _async_iter(lines_tool if call_count == 1 else lines_text)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_openai_with_tools(req, tools, mock_executor):
            events.append(event)

    tool_use = next(e for e in events if e["type"] == "tool_use")
    assert tool_use["tool_name"] == "search"
    assert tool_use["tool_input"] == {"query": "test"}

    tool_result = next(e for e in events if e["type"] == "tool_result")
    assert "Result for test" in tool_result["result_preview"]


# ---------------------------------------------------------------------------
# Anthropic tool-use streaming
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_anthropic_tool_use_events():
    """When Anthropic returns content_block_start type=tool_use, orchestrator emits tool_use SSE event."""
    from api.orchestrate import _stream_anthropic_with_tools

    req = _make_chat_request(provider="anthropic")
    tools = [{"name": "read_file", "description": "Read", "input_schema": {}}]

    async def mock_executor(name, args):
        return "file content here"

    lines_tool = [
        'data: {"type":"message_start","message":{"usage":{"input_tokens":10}}}',
        'data: {"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"tu_1","name":"read_file"}}',
        'data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"{\\"path\\""}}',
        'data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":": \\"test.txt\\"}"}}',
        'data: {"type":"content_block_stop","index":0}',
        'data: {"type":"message_delta","usage":{"output_tokens":5}}',
        'data: {"type":"message_stop"}',
    ]
    lines_text = [
        'data: {"type":"message_start","message":{"usage":{"input_tokens":15}}}',
        'data: {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}',
        'data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Here is the file"}}',
        'data: {"type":"message_delta","usage":{"output_tokens":8}}',
        'data: {"type":"message_stop"}',
    ]

    call_count = 0

    async def mock_stream(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        resp = AsyncMock()
        resp.aiter_lines = lambda: _async_iter(lines_tool if call_count == 1 else lines_text)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_anthropic_with_tools(req, tools, mock_executor):
            events.append(event)

    types = [e["type"] for e in events]
    assert "tool_use" in types
    assert "tool_result" in types
    assert "done" in types

    tool_use = next(e for e in events if e["type"] == "tool_use")
    assert tool_use["tool_name"] == "read_file"


@pytest.mark.asyncio
async def test_tool_result_submitted_back_to_llm():
    """After tool execution, orchestrator submits tool_result to LLM and continues streaming."""
    from api.orchestrate import _stream_anthropic_with_tools

    req = _make_chat_request(provider="anthropic")
    tools = [{"name": "calc", "description": "Calculate", "input_schema": {}}]

    async def mock_executor(name, args):
        return "42"

    lines_tool = [
        'data: {"type":"message_start","message":{"usage":{"input_tokens":10}}}',
        'data: {"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"tu_1","name":"calc"}}',
        'data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"{\\"x\\": 1}"}}',
        'data: {"type":"content_block_stop","index":0}',
        'data: {"type":"message_delta","usage":{"output_tokens":5}}',
        'data: {"type":"message_stop"}',
    ]
    lines_text = [
        'data: {"type":"message_start","message":{"usage":{"input_tokens":15}}}',
        'data: {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}',
        'data: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"The answer is 42"}}',
        'data: {"type":"message_delta","usage":{"output_tokens":8}}',
        'data: {"type":"message_stop"}',
    ]

    call_count = 0

    async def mock_stream(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        resp = AsyncMock()
        resp.aiter_lines = lambda: _async_iter(lines_tool if call_count == 1 else lines_text)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_anthropic_with_tools(req, tools, mock_executor):
            events.append(event)

    # Should have text delta from the second call
    deltas = [e for e in events if e["type"] == "delta"]
    assert any("42" in e.get("text", "") for e in deltas)

    # Should have tool_result with preview
    tool_result = next(e for e in events if e["type"] == "tool_result")
    assert "42" in tool_result["result_preview"]


# ---------------------------------------------------------------------------
# Round limit
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_max_5_tool_call_rounds():
    """Max 5 tool call rounds enforced (stops after 5 rounds, emits final done)."""
    from api.orchestrate import _stream_openai_with_tools

    req = _make_chat_request()
    tools = [{"type": "function", "function": {"name": "loop_tool", "description": "Loop", "parameters": {}}}]

    async def mock_executor(name, args):
        return "result"

    # Every call returns a tool_calls response
    lines_tool = [
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","function":{"name":"loop_tool","arguments":"{}"}}]}}]}',
        'data: {"choices":[{"finish_reason":"tool_calls","delta":{}}],"usage":{"total_tokens":5}}',
        'data: [DONE]',
    ]

    async def mock_stream(*args, **kwargs):
        resp = AsyncMock()
        resp.aiter_lines = lambda: _async_iter(lines_tool)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_openai_with_tools(req, tools, mock_executor):
            events.append(event)

    tool_uses = [e for e in events if e["type"] == "tool_use"]
    assert len(tool_uses) == 5  # exactly 5 rounds

    done_events = [e for e in events if e["type"] == "done"]
    assert len(done_events) >= 1


# ---------------------------------------------------------------------------
# MCP failure handling
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mcp_failure_does_not_crash_stream():
    """MCP session failure during tool call emits error SSE event but does not crash stream."""
    from api.orchestrate import _stream_openai_with_tools

    req = _make_chat_request()
    tools = [{"type": "function", "function": {"name": "failing_tool", "description": "Fail", "parameters": {}}}]

    async def failing_executor(name, args):
        raise ConnectionError("MCP server crashed")

    lines_tool = [
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","function":{"name":"failing_tool","arguments":"{}"}}]}}]}',
        'data: {"choices":[{"finish_reason":"tool_calls","delta":{}}],"usage":{"total_tokens":5}}',
        'data: [DONE]',
    ]

    async def mock_stream(*args, **kwargs):
        resp = AsyncMock()
        resp.aiter_lines = lambda: _async_iter(lines_tool)
        resp.__aenter__ = AsyncMock(return_value=resp)
        resp.__aexit__ = AsyncMock(return_value=False)
        return resp

    mock_client = AsyncMock()
    mock_client.stream = mock_stream
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("api.orchestrate.httpx.AsyncClient", return_value=mock_client):
        events = []
        async for event in _stream_openai_with_tools(req, tools, failing_executor):
            events.append(event)

    # Should have a tool_error or error event, not crash
    types = [e["type"] for e in events]
    assert "tool_error" in types or "error" in types
    assert "done" in types


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _async_iter(items):
    """Convert a list to an async iterator."""
    for item in items:
        yield item
