"""SSE streaming chat endpoint -- proxies LLM provider responses token-by-token."""

import json
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class HistoryMessage(BaseModel):
    role: str
    content: str


class ChatStreamRequest(BaseModel):
    conversation_id: str
    message_content: str
    personality_id: str
    provider: str  # "openai" or "anthropic"
    model: str
    system_prompt: str
    api_key: str
    history: list[HistoryMessage]


class ChatNameRequest(BaseModel):
    message: str
    provider: str  # "openai" or "anthropic"
    api_key: str


# ---------------------------------------------------------------------------
# SSE helpers
# ---------------------------------------------------------------------------


def _sse_event(data: dict) -> str:
    """Format a dict as an SSE data line."""
    return f"data: {json.dumps(data)}\n\n"


# ---------------------------------------------------------------------------
# Provider-specific streaming generators
# ---------------------------------------------------------------------------


async def stream_openai(
    request: ChatStreamRequest,
) -> AsyncGenerator[str, None]:
    """Stream from OpenAI chat completions and yield normalized SSE events."""
    messages = [{"role": m.role, "content": m.content} for m in request.history]

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {request.api_key}"},
                json={
                    "model": request.model,
                    "messages": [
                        {"role": "system", "content": request.system_prompt},
                        *messages,
                    ],
                    "stream": True,
                },
            ) as resp:
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        yield _sse_event({"type": "done"})
                        return
                    try:
                        chunk = json.loads(payload)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        text = delta.get("content")
                        if text:
                            yield _sse_event({"type": "delta", "text": text})
                    except (json.JSONDecodeError, IndexError, KeyError):
                        continue
    except Exception as exc:
        yield _sse_event({"type": "error", "message": str(exc)})


async def stream_anthropic(
    request: ChatStreamRequest,
) -> AsyncGenerator[str, None]:
    """Stream from Anthropic messages API and yield normalized SSE events."""
    messages = [{"role": m.role, "content": m.content} for m in request.history]

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": request.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": request.model,
                    "max_tokens": 4096,
                    "system": request.system_prompt,
                    "messages": messages,
                    "stream": True,
                },
            ) as resp:
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[len("data:"):].strip()
                    try:
                        chunk = json.loads(payload)
                        event_type = chunk.get("type", "")
                        if event_type == "content_block_delta":
                            text = chunk.get("delta", {}).get("text", "")
                            if text:
                                yield _sse_event({"type": "delta", "text": text})
                        elif event_type == "message_stop":
                            yield _sse_event({"type": "done"})
                            return
                    except (json.JSONDecodeError, KeyError):
                        continue
    except Exception as exc:
        yield _sse_event({"type": "error", "message": str(exc)})


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/stream")
async def chat_stream(request: ChatStreamRequest):
    """Stream LLM response as SSE events."""
    if request.provider == "openai":
        generator = stream_openai(request)
    elif request.provider == "anthropic":
        generator = stream_anthropic(request)
    else:
        async def error_gen():
            yield _sse_event({
                "type": "error",
                "message": f"Unknown provider: {request.provider}",
            })
        generator = error_gen()

    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Auto-naming endpoint
# ---------------------------------------------------------------------------

NAME_SYSTEM_PROMPT = (
    "Generate a short 3-5 word title for this conversation based on the "
    "user's message. Return only the title, nothing else."
)


@router.post("/name")
async def chat_name(request: ChatNameRequest):
    """Generate a short conversation title from the first user message."""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if request.provider == "openai":
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {request.api_key}"},
                    json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": NAME_SYSTEM_PROMPT},
                            {"role": "user", "content": request.message},
                        ],
                        "max_tokens": 20,
                    },
                )
                data = resp.json()
                title = data["choices"][0]["message"]["content"].strip().strip('"')
            elif request.provider == "anthropic":
                resp = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": request.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": "claude-3-haiku-20240307",
                        "max_tokens": 20,
                        "system": NAME_SYSTEM_PROMPT,
                        "messages": [
                            {"role": "user", "content": request.message},
                        ],
                    },
                )
                data = resp.json()
                title = data["content"][0]["text"].strip().strip('"')
            else:
                return {"title": "New Conversation"}

            return {"title": title[:60]}  # cap length
    except Exception:
        return {"title": "New Conversation"}
