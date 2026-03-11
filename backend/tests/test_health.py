"""Tests for the health check endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health_returns_ok(client):
    """GET /health should return 200 with status 'ok'."""
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data


@pytest.mark.asyncio
async def test_health_includes_version(client):
    """GET /health should include a version string."""
    resp = await client.get("/health")
    data = resp.json()
    assert data["version"] == "0.1.0"
