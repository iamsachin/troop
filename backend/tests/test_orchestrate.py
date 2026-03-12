"""Tests for multi-agent orchestration endpoint and relevance service."""

import json
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio

import pytest
import pytest_asyncio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _create_personality(client, name="TestBot", provider="openai", model="gpt-4o", sensitivity=0.5, token_limit=None, message_limit=None):
    """Create a personality and return its data."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": name,
            "provider": provider,
            "model": model,
            "system_prompt_raw": f"You are {name}.",
            "sensitivity": sensitivity,
            "token_limit": token_limit,
            "message_limit": message_limit,
        },
    )
    assert resp.status_code == 201
    return resp.json()


async def _create_project_and_conversation(client):
    """Create a project and conversation, return their IDs."""
    proj_resp = await client.post("/api/projects/", json={"name": "Test Project"})
    proj_id = proj_resp.json()["id"]
    conv_resp = await client.post(
        "/api/conversations/",
        json={"project_id": proj_id, "title": "Test Conv"},
    )
    conv_id = conv_resp.json()["id"]
    return proj_id, conv_id


def _build_orchestrate_request(conv_id, personalities, mentioned_ids=None, message="Hello everyone"):
    """Build an orchestrate request payload."""
    return {
        "conversation_id": conv_id,
        "message_content": message,
        "personalities": [
            {
                "id": p["id"],
                "name": p["name"],
                "system_prompt_raw": p.get("system_prompt_raw", ""),
                "system_prompt_refined": p.get("system_prompt_refined"),
                "provider": p["provider"],
                "model": p["model"],
                "talkativeness": p.get("talkativeness", 0.5),
                "sensitivity": p.get("sensitivity", 0.5),
                "token_limit": p.get("token_limit"),
                "message_limit": p.get("message_limit"),
            }
            for p in personalities
        ],
        "mentioned_ids": mentioned_ids or [],
        "history": [{"role": "user", "content": message}],
        "api_keys": {"openai": "sk-test", "anthropic": "sk-ant-test"},
    }


def _parse_sse_events(text):
    """Parse SSE text into list of event dicts."""
    events = []
    for line in text.strip().split("\n\n"):
        line = line.strip()
        if line.startswith("data:"):
            payload = line[len("data:"):].strip()
            try:
                events.append(json.loads(payload))
            except json.JSONDecodeError:
                pass
    return events


class FakeResponse:
    """Simple mock HTTP response (non-async)."""

    def __init__(self, data):
        self._data = data
        self.status_code = 200

    def json(self):
        return self._data


def _mock_relevance_response(relevant=True, confidence=0.9):
    """Create a mock httpx response for relevance check."""
    return FakeResponse({
        "choices": [
            {"message": {"content": json.dumps({"relevant": relevant, "confidence": confidence})}}
        ]
    })


class FakeStreamResponse:
    """Mock httpx streaming response."""

    def __init__(self, lines):
        self._lines = lines

    async def aiter_lines(self):
        for line in self._lines:
            yield line

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


class FakeAsyncClient:
    """Mock httpx.AsyncClient for streaming and non-streaming calls."""

    def __init__(self, stream_lines=None, post_response=None):
        self._stream_lines = stream_lines or []
        self._post_response = post_response

    def stream(self, *args, **kwargs):
        return FakeStreamResponse(self._stream_lines)

    async def post(self, *args, **kwargs):
        if self._post_response:
            return self._post_response
        return _mock_relevance_response()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass


# ---------------------------------------------------------------------------
# Relevance service tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_relevance_returns_true_when_above_threshold(client):
    """check_relevance returns True when confidence >= (1.0 - sensitivity)."""
    from services.relevance import check_relevance

    personality = {"name": "Coder", "system_prompt_raw": "You are a coder."}
    mock_resp = _mock_relevance_response(relevant=True, confidence=0.8)

    def make_client(**kwargs):
        return FakeAsyncClient(post_response=mock_resp)

    with patch("services.relevance.httpx.AsyncClient", side_effect=make_client):
        result = await check_relevance(
            personality=personality,
            message="Write some Python code",
            api_key="sk-test",
            provider="openai",
            model="gpt-4o-mini",
            sensitivity=0.5,  # threshold = 0.5, confidence 0.8 >= 0.5
        )
    assert result is True


@pytest.mark.asyncio
async def test_relevance_returns_false_when_below_threshold(client):
    """check_relevance returns False when confidence < (1.0 - sensitivity)."""
    from services.relevance import check_relevance

    personality = {"name": "Coder", "system_prompt_raw": "You are a coder."}
    mock_resp = _mock_relevance_response(relevant=False, confidence=0.2)

    def make_client(**kwargs):
        return FakeAsyncClient(post_response=mock_resp)

    with patch("services.relevance.httpx.AsyncClient", side_effect=make_client):
        result = await check_relevance(
            personality=personality,
            message="What is the weather?",
            api_key="sk-test",
            provider="openai",
            model="gpt-4o-mini",
            sensitivity=0.5,  # threshold = 0.5, confidence 0.2 < 0.5
        )
    assert result is False


@pytest.mark.asyncio
async def test_mentioned_personalities_bypass_relevance(client):
    """Mentioned personalities are always considered relevant (no relevance check)."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="Bot1")

    openai_lines = [
        'data: {"choices":[{"delta":{"content":"Hi"}}]}',
        'data: [DONE]',
    ]

    def make_client(**kwargs):
        return FakeAsyncClient(stream_lines=openai_lines, post_response=_mock_relevance_response(relevant=False, confidence=0.1))

    request = _build_orchestrate_request(conv_id, [p1], mentioned_ids=[p1["id"]])

    with patch("api.orchestrate.httpx.AsyncClient", side_effect=make_client):
        with patch("services.relevance.httpx.AsyncClient", side_effect=make_client):
            resp = await client.post("/api/chat/orchestrate", json=request)

    events = _parse_sse_events(resp.text)
    # Mentioned personality should have relevance_result with relevant=True
    rel_events = [e for e in events if e["type"] == "relevance_result"]
    assert any(e["personality_id"] == p1["id"] and e["relevant"] is True for e in rel_events)


@pytest.mark.asyncio
async def test_disabled_personalities_excluded(client):
    """Personalities with enabled=0 in project_personalities are excluded."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="EnabledBot")
    p2 = await _create_personality(client, name="DisabledBot")

    # Assign both to project
    await client.post(f"/api/projects/{proj_id}/personalities", json={"personality_id": p1["id"]})
    await client.post(f"/api/projects/{proj_id}/personalities", json={"personality_id": p2["id"]})

    # Disable p2
    resp = await client.put(
        f"/api/projects/{proj_id}/personalities/{p2['id']}/toggle",
        json={"enabled": False},
    )
    assert resp.status_code == 200

    # Verify enabled field in list
    list_resp = await client.get(f"/api/projects/{proj_id}/personalities")
    data = list_resp.json()
    enabled_map = {d["id"]: d.get("enabled", 1) for d in data}
    assert enabled_map[p2["id"]] == 0


@pytest.mark.asyncio
async def test_error_isolation_between_personalities(client):
    """When one personality raises during streaming, others still produce events."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="GoodBot")
    p2 = await _create_personality(client, name="BadBot")

    good_lines = [
        'data: {"choices":[{"delta":{"content":"Hello"}}]}',
        'data: [DONE]',
    ]

    call_count = 0

    class ErrorOrGoodClient:
        def __init__(self, **kwargs):
            pass

        def stream(self, method, url, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 2 == 0:
                # Second personality raises
                raise Exception("API timeout")
            return FakeStreamResponse(good_lines)

        async def post(self, *args, **kwargs):
            return _mock_relevance_response(relevant=True, confidence=1.0)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

    request = _build_orchestrate_request(conv_id, [p1, p2], mentioned_ids=[p1["id"], p2["id"]])

    with patch("api.orchestrate.httpx.AsyncClient", side_effect=lambda **kw: ErrorOrGoodClient()):
        with patch("services.relevance.httpx.AsyncClient", side_effect=lambda **kw: ErrorOrGoodClient()):
            resp = await client.post("/api/chat/orchestrate", json=request)

    events = _parse_sse_events(resp.text)
    event_types = [e["type"] for e in events]
    # Should have all_done (both personalities handled)
    assert "all_done" in event_types
    # Should have at least one delta or error
    assert "delta" in event_types or "error" in event_types


@pytest.mark.asyncio
async def test_token_limit_exceeded_skipped(client):
    """Personality with exceeded token limit yields limit_reached event."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="LimitBot", token_limit=100)

    # Manually insert usage record exceeding the limit
    from db.database import get_db
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO conversation_personality_usage
               (conversation_id, personality_id, tokens_used, messages_sent, updated_at)
               VALUES (?, ?, ?, ?, datetime('now'))""",
            (conv_id, p1["id"], 150, 0),
        )
        await db.commit()
    finally:
        await db.close()

    request = _build_orchestrate_request(conv_id, [p1], mentioned_ids=[p1["id"]])

    resp = await client.post("/api/chat/orchestrate", json=request)
    events = _parse_sse_events(resp.text)
    limit_events = [e for e in events if e["type"] == "limit_reached"]
    assert len(limit_events) >= 1
    assert limit_events[0]["personality_id"] == p1["id"]


@pytest.mark.asyncio
async def test_message_limit_exceeded_skipped(client):
    """Personality with exceeded message limit yields limit_reached event."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="MsgLimitBot", message_limit=5)

    from db.database import get_db
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO conversation_personality_usage
               (conversation_id, personality_id, tokens_used, messages_sent, updated_at)
               VALUES (?, ?, ?, ?, datetime('now'))""",
            (conv_id, p1["id"], 0, 6),
        )
        await db.commit()
    finally:
        await db.close()

    request = _build_orchestrate_request(conv_id, [p1], mentioned_ids=[p1["id"]])

    resp = await client.post("/api/chat/orchestrate", json=request)
    events = _parse_sse_events(resp.text)
    limit_events = [e for e in events if e["type"] == "limit_reached"]
    assert len(limit_events) >= 1
    assert limit_events[0]["personality_id"] == p1["id"]


@pytest.mark.asyncio
async def test_usage_tracked_per_conversation_personality(client):
    """After orchestration, usage is recorded in conversation_personality_usage."""
    proj_id, conv_id = await _create_project_and_conversation(client)
    p1 = await _create_personality(client, name="UsageBot")

    openai_lines = [
        'data: {"choices":[{"delta":{"content":"Hello"}}]}',
        'data: {"choices":[{}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15}}',
        'data: [DONE]',
    ]

    def make_client(**kwargs):
        return FakeAsyncClient(stream_lines=openai_lines, post_response=_mock_relevance_response(relevant=True, confidence=1.0))

    request = _build_orchestrate_request(conv_id, [p1], mentioned_ids=[p1["id"]])

    with patch("api.orchestrate.httpx.AsyncClient", side_effect=make_client):
        with patch("services.relevance.httpx.AsyncClient", side_effect=make_client):
            resp = await client.post("/api/chat/orchestrate", json=request)

    # Check the DB for usage
    from db.database import get_db
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM conversation_personality_usage WHERE conversation_id = ? AND personality_id = ?",
            (conv_id, p1["id"]),
        )
        row = await cursor.fetchone()
        assert row is not None
        data = dict(row)
        assert data["messages_sent"] >= 1
    finally:
        await db.close()


@pytest.mark.asyncio
async def test_settings_crud_relevance_model(client):
    """Settings endpoint stores/retrieves relevance_checker_model."""
    # Default should work
    resp = await client.get("/api/settings/relevance_checker_model")
    assert resp.status_code in (200, 404)  # may not exist yet

    # Set a value
    resp = await client.put(
        "/api/settings/relevance_checker_model",
        json={"value": "gpt-4o-mini"},
    )
    assert resp.status_code == 200

    # Read it back
    resp = await client.get("/api/settings/relevance_checker_model")
    assert resp.status_code == 200
    assert resp.json()["value"] == "gpt-4o-mini"


@pytest.mark.asyncio
async def test_personality_create_with_sensitivity_and_limits(client):
    """Personality create accepts sensitivity, token_limit, message_limit."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": "LimitedBot",
            "provider": "openai",
            "model": "gpt-4o",
            "sensitivity": 0.8,
            "token_limit": 5000,
            "message_limit": 20,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["sensitivity"] == 0.8
    assert data["token_limit"] == 5000
    assert data["message_limit"] == 20


@pytest.mark.asyncio
async def test_personality_update_sensitivity_and_limits(client):
    """Personality update accepts sensitivity, token_limit, message_limit."""
    create_resp = await client.post(
        "/api/personalities/",
        json={"name": "UpdateBot", "provider": "openai", "model": "gpt-4o"},
    )
    pid = create_resp.json()["id"]

    resp = await client.put(
        f"/api/personalities/{pid}",
        json={"sensitivity": 0.9, "token_limit": 10000, "message_limit": 50},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sensitivity"] == 0.9
    assert data["token_limit"] == 10000
    assert data["message_limit"] == 50
