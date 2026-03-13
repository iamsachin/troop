"""Tests for MCP config CRUD API and tool format conversion."""

import json
from types import SimpleNamespace

import pytest


async def _create_personality(client) -> str:
    """Helper to create a personality and return its id."""
    resp = await client.post(
        "/api/personalities/",
        json={
            "name": "Test Bot",
            "provider": "openai",
            "model": "gpt-4o",
            "system_prompt_raw": "You are a test bot.",
        },
    )
    assert resp.status_code == 201
    return resp.json()["id"]


# ---------------------------------------------------------------------------
# CRUD Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_mcp_config(client):
    """POST /api/mcp/{personality_id} creates config and returns 201."""
    pid = await _create_personality(client)
    resp = await client.post(
        f"/api/mcp/{pid}",
        json={
            "name": "filesystem",
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem"],
            "env": {"HOME": "/tmp"},
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "filesystem"
    assert data["command"] == "npx"
    assert data["args"] == ["-y", "@modelcontextprotocol/server-filesystem"]
    assert data["env"] == {"HOME": "/tmp"}
    assert data["enabled"] is True
    assert "id" in data


@pytest.mark.asyncio
async def test_list_mcp_configs(client):
    """GET /api/mcp/{personality_id} returns list of configs."""
    pid = await _create_personality(client)
    await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server1", "command": "cmd1"},
    )
    await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server2", "command": "cmd2", "args": ["--flag"]},
    )
    resp = await client.get(f"/api/mcp/{pid}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    names = {c["name"] for c in data}
    assert names == {"server1", "server2"}
    server2 = next(c for c in data if c["name"] == "server2")
    assert server2["args"] == ["--flag"]


@pytest.mark.asyncio
async def test_update_mcp_config(client):
    """PUT /api/mcp/{config_id} updates config fields."""
    pid = await _create_personality(client)
    create_resp = await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server", "command": "old_cmd"},
    )
    config_id = create_resp.json()["id"]

    resp = await client.put(
        f"/api/mcp/{config_id}",
        json={"command": "new_cmd", "name": "updated_server"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["command"] == "new_cmd"
    assert data["name"] == "updated_server"


@pytest.mark.asyncio
async def test_delete_mcp_config(client):
    """DELETE /api/mcp/{config_id} removes config."""
    pid = await _create_personality(client)
    create_resp = await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server", "command": "cmd"},
    )
    config_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/mcp/{config_id}")
    assert resp.status_code == 200
    assert resp.json() == {"status": "deleted"}

    list_resp = await client.get(f"/api/mcp/{pid}")
    assert len(list_resp.json()) == 0


@pytest.mark.asyncio
async def test_personality_deletion_cascades_mcp_configs(client):
    """Deleting a personality cascades to delete its MCP configs."""
    pid = await _create_personality(client)
    await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server", "command": "cmd"},
    )
    await client.delete(f"/api/personalities/{pid}")
    resp = await client.get(f"/api/mcp/{pid}")
    assert resp.status_code == 200
    assert len(resp.json()) == 0


@pytest.mark.asyncio
async def test_disable_mcp_config(client):
    """PUT /api/mcp/{config_id} with enabled=false disables the config."""
    pid = await _create_personality(client)
    create_resp = await client.post(
        f"/api/mcp/{pid}",
        json={"name": "server", "command": "cmd"},
    )
    config_id = create_resp.json()["id"]

    resp = await client.put(
        f"/api/mcp/{config_id}",
        json={"enabled": False},
    )
    assert resp.status_code == 200
    assert resp.json()["enabled"] is False


# ---------------------------------------------------------------------------
# Tool format conversion tests
# ---------------------------------------------------------------------------


def test_mcp_tools_to_anthropic():
    """mcp_tools_to_anthropic converts MCP tool list to Anthropic format."""
    from services.mcp_manager import mcp_tools_to_anthropic

    tools = [
        SimpleNamespace(
            name="read_file",
            description="Read a file",
            inputSchema={"type": "object", "properties": {"path": {"type": "string"}}},
        ),
        SimpleNamespace(
            name="list_dir",
            description=None,
            inputSchema={"type": "object", "properties": {}},
        ),
    ]
    result = mcp_tools_to_anthropic(tools)
    assert len(result) == 2
    assert result[0] == {
        "name": "read_file",
        "description": "Read a file",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}},
    }
    assert result[1]["description"] == ""


def test_mcp_tools_to_openai():
    """mcp_tools_to_openai converts MCP tool list to OpenAI function format."""
    from services.mcp_manager import mcp_tools_to_openai

    tools = [
        SimpleNamespace(
            name="read_file",
            description="Read a file",
            inputSchema={"type": "object", "properties": {"path": {"type": "string"}}},
        ),
    ]
    result = mcp_tools_to_openai(tools)
    assert len(result) == 1
    assert result[0] == {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file",
            "parameters": {"type": "object", "properties": {"path": {"type": "string"}}},
        },
    }
