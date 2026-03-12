"""Shared test fixtures for backend tests."""

import os
import tempfile

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Override DB_PATH before importing app modules
_test_db_fd, _test_db_path = tempfile.mkstemp(suffix=".db")
os.close(_test_db_fd)

import db.database as database_module

database_module.DB_PATH = _test_db_path


from db.migrations import init_db  # noqa: E402
from main import app  # noqa: E402


@pytest_asyncio.fixture
async def client():
    """Async test client for the FastAPI app."""
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def _cleanup_test_db():
    """Ensure test database is cleaned up after each test."""
    yield
    if os.path.exists(_test_db_path):
        try:
            os.unlink(_test_db_path)
        except OSError:
            pass
    # Also clean WAL/SHM files
    for suffix in ["-wal", "-shm"]:
        path = _test_db_path + suffix
        if os.path.exists(path):
            try:
                os.unlink(path)
            except OSError:
                pass
