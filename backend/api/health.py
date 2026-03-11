"""Health check endpoint -- fast, no DB dependency."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Return health status. Used by Tauri sidecar polling."""
    return {"status": "ok", "version": "0.1.0"}
