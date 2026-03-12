"""Prompt refinement endpoint -- calls AI provider to refine a raw system prompt."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import httpx

router = APIRouter()


class RefineRequest(BaseModel):
    raw_prompt: str
    name: str = ""  # personality name for context
    provider: str  # "openai" or "anthropic"
    api_key: str  # passed from frontend (from keychain)


class RefineResponse(BaseModel):
    refined_prompt: str


REFINE_SYSTEM_PROMPT = (
    "You are a prompt engineering expert. Take the user's raw instructions "
    "for an AI personality and refine them into a clear, well-structured "
    "system prompt. Preserve the user's intent and personality traits. "
    "Output ONLY the refined system prompt."
)


@router.post("/", response_model=RefineResponse)
async def refine_prompt(req: RefineRequest):
    """Refine a raw system prompt using an AI provider."""
    if not req.raw_prompt.strip():
        raise HTTPException(status_code=400, detail="raw_prompt must not be empty")

    user_message = req.raw_prompt
    if req.name:
        user_message = f"Personality name: {req.name}\n\nRaw instructions:\n{req.raw_prompt}"

    if req.provider == "openai":
        return await _refine_openai(user_message, req.api_key)
    elif req.provider == "anthropic":
        return await _refine_anthropic(user_message, req.api_key)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {req.provider}")


async def _refine_openai(raw_prompt: str, api_key: str) -> RefineResponse:
    """Call OpenAI chat completions to refine the prompt."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": REFINE_SYSTEM_PROMPT},
                    {"role": "user", "content": raw_prompt},
                ],
            },
        )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"OpenAI API error: {resp.status_code}",
            )
        data = resp.json()
        refined = data["choices"][0]["message"]["content"]
        return RefineResponse(refined_prompt=refined)


async def _refine_anthropic(raw_prompt: str, api_key: str) -> RefineResponse:
    """Call Anthropic messages API to refine the prompt."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-haiku-4-5-20251001",
                "max_tokens": 1024,
                "system": REFINE_SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": raw_prompt}],
            },
        )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Anthropic API error: {resp.status_code}",
            )
        data = resp.json()
        refined = data["content"][0]["text"]
        return RefineResponse(refined_prompt=refined)
