"""API key validation endpoints.

Does NOT store keys -- that is handled by the frontend via OS keyring.
"""

from fastapi import APIRouter
from pydantic import BaseModel

import httpx

router = APIRouter()


class KeyValidationRequest(BaseModel):
    provider: str  # "openai" or "anthropic"
    key: str


class KeyValidationResponse(BaseModel):
    valid: bool
    error: str | None = None


@router.post("/validate", response_model=KeyValidationResponse)
async def validate_key(req: KeyValidationRequest):
    """Validate an API key by making a test call to the provider."""
    try:
        if req.provider == "openai":
            return await _validate_openai(req.key)
        elif req.provider == "anthropic":
            return await _validate_anthropic(req.key)
        else:
            return KeyValidationResponse(
                valid=False, error=f"Unknown provider: {req.provider}"
            )
    except httpx.TimeoutException:
        return KeyValidationResponse(valid=False, error="Request timed out")
    except Exception as e:
        return KeyValidationResponse(valid=False, error=str(e))


async def _validate_openai(key: str) -> KeyValidationResponse:
    """Test OpenAI key by listing models."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.openai.com/v1/models",
            headers={"Authorization": f"Bearer {key}"},
        )
        if resp.status_code == 200:
            return KeyValidationResponse(valid=True)
        else:
            body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            error_msg = body.get("error", {}).get("message", f"HTTP {resp.status_code}")
            return KeyValidationResponse(valid=False, error=error_msg)


async def _validate_anthropic(key: str) -> KeyValidationResponse:
    """Test Anthropic key by sending a minimal messages request."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1,
                "messages": [{"role": "user", "content": "hi"}],
            },
        )
        if resp.status_code == 200:
            return KeyValidationResponse(valid=True)
        else:
            body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            error_msg = body.get("error", {}).get("message", f"HTTP {resp.status_code}")
            return KeyValidationResponse(valid=False, error=error_msg)
