"""Simple IPC verification endpoint to prove the three-tier chain works."""

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class EchoRequest(BaseModel):
    message: str


class EchoResponse(BaseModel):
    echo: str
    timestamp: str


@router.post("/echo", response_model=EchoResponse)
async def echo(req: EchoRequest):
    """Echo back the message with a timestamp."""
    return EchoResponse(
        echo=req.message,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
