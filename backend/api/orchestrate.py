"""Multiplexed SSE orchestration endpoint for multi-agent chat."""

import asyncio
import json
import re
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from api.chat import HistoryMessage, ChatStreamRequest, _sse_event
from db.database import get_db
from services.crawl import crawl_url
from services.relevance import check_relevance

router = APIRouter()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------


class PersonalityPayload(BaseModel):
    id: str
    name: str
    system_prompt_raw: str = ""
    system_prompt_refined: str | None = None
    provider: str
    model: str
    talkativeness: float = 0.5
    sensitivity: float = 0.5
    token_limit: int | None = None
    message_limit: int | None = None


class OrchestrateRequest(BaseModel):
    conversation_id: str
    message_content: str
    personalities: list[PersonalityPayload]
    mentioned_ids: list[str] = []
    history: list[HistoryMessage] = []
    api_keys: dict[str, str] = {}  # provider -> api_key
    relevance_model: str | None = None
    relevance_provider: str | None = None
    relevance_api_key: str | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _get_usage(conversation_id: str, personality_id: str) -> dict:
    """Get current usage for a conversation-personality pair."""
    db = await get_db()
    try:
        cursor = await db.execute(
            """SELECT tokens_used, messages_sent
               FROM conversation_personality_usage
               WHERE conversation_id = ? AND personality_id = ?""",
            (conversation_id, personality_id),
        )
        row = await cursor.fetchone()
        if row:
            return {"tokens_used": row[0], "messages_sent": row[1]}
        return {"tokens_used": 0, "messages_sent": 0}
    finally:
        await db.close()


async def _update_usage(
    conversation_id: str, personality_id: str, tokens: int, messages: int
) -> None:
    """Update usage counters for a conversation-personality pair."""
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            """INSERT INTO conversation_personality_usage
               (conversation_id, personality_id, tokens_used, messages_sent, updated_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(conversation_id, personality_id)
               DO UPDATE SET
                 tokens_used = tokens_used + excluded.tokens_used,
                 messages_sent = messages_sent + excluded.messages_sent,
                 updated_at = excluded.updated_at""",
            (conversation_id, personality_id, tokens, messages, now),
        )
        await db.commit()
    finally:
        await db.close()


async def _log_activity(
    conversation_id: str, personality_id: str, event_type: str, detail: str | None = None
) -> None:
    """Log an activity event for the personality activity panel."""
    db = await get_db()
    try:
        aid = uuid.uuid4().hex
        await db.execute(
            """INSERT INTO personality_activity_log
               (id, conversation_id, personality_id, event_type, detail)
               VALUES (?, ?, ?, ?, ?)""",
            (aid, conversation_id, personality_id, event_type, detail),
        )
        await db.commit()
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Knowledge injection and URL preprocessing
# ---------------------------------------------------------------------------

URL_PATTERN = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')
MAX_URLS = 3
MAX_URL_CONTENT_CHARS = 5000


def build_system_prompt(
    base_prompt: str, knowledge_items: list[dict], max_chars: int = 100000
) -> tuple[str, bool]:
    """Assemble system prompt by appending knowledge items.

    Each item is wrapped in section headers. If total length exceeds max_chars,
    items are truncated from the end (newest added last, truncated first).

    Returns:
        (enriched_prompt, truncated) where truncated is True if items were cut.
    """
    if not knowledge_items:
        return (base_prompt, False)

    sections = []
    for item in knowledge_items:
        section = f"\n\n--- KNOWLEDGE: {item['name']} ---\n{item['content']}\n--- END KNOWLEDGE ---"
        sections.append(section)

    # Build full prompt and check length
    full = base_prompt + "".join(sections)
    if len(full) <= max_chars:
        return (full, False)

    # Truncate from the end until within limit
    truncated_prompt = base_prompt
    for section in sections:
        candidate = truncated_prompt + section
        if len(candidate) > max_chars:
            return (truncated_prompt, True)
        truncated_prompt = candidate

    return (truncated_prompt, True)


async def preprocess_urls(message: str) -> tuple[str, list[dict]]:
    """Detect URLs in message, crawl them, and append content.

    Returns:
        (enriched_message, previews) where previews is list of
        {url, title, preview, error?} dicts.
    """
    urls = URL_PATTERN.findall(message)
    if not urls:
        return (message, [])

    urls = urls[:MAX_URLS]
    enriched = message
    previews = []

    for url in urls:
        try:
            result = await crawl_url(url)
            content = result["content"][:MAX_URL_CONTENT_CHARS]
            title = result.get("title", "")
            enriched += f"\n\n--- Fetched from {url} ---\n{content}\n--- END ---"
            previews.append({
                "url": url,
                "title": title,
                "preview": content[:200],
            })
        except Exception:
            previews.append({
                "url": url,
                "title": "",
                "preview": "",
                "error": True,
            })

    return (enriched, previews)


# ---------------------------------------------------------------------------
# Streaming helpers
# ---------------------------------------------------------------------------


async def _stream_openai_with_usage(
    request: ChatStreamRequest,
) -> AsyncGenerator[dict, None]:
    """Stream OpenAI with usage tracking. Yields raw event dicts (not SSE formatted)."""
    messages = [{"role": m.role, "content": m.content} for m in request.history]
    total_tokens = 0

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
                    "stream_options": {"include_usage": True},
                },
            ) as resp:
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line.startswith("data:"):
                        continue
                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        yield {"type": "done", "usage": {"total_tokens": total_tokens}}
                        return
                    try:
                        chunk = json.loads(payload)
                        # Check for usage in final chunk
                        usage = chunk.get("usage")
                        if usage:
                            total_tokens = usage.get("total_tokens", 0)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        text = delta.get("content")
                        if text:
                            yield {"type": "delta", "text": text}
                    except (json.JSONDecodeError, IndexError, KeyError):
                        continue
    except Exception as exc:
        yield {"type": "error", "message": str(exc)}


async def _stream_anthropic_with_usage(
    request: ChatStreamRequest,
) -> AsyncGenerator[dict, None]:
    """Stream Anthropic with usage tracking. Yields raw event dicts."""
    messages = [{"role": m.role, "content": m.content} for m in request.history]
    input_tokens = 0
    output_tokens = 0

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
                        if event_type == "message_start":
                            usage = chunk.get("message", {}).get("usage", {})
                            input_tokens = usage.get("input_tokens", 0)
                        elif event_type == "content_block_delta":
                            text = chunk.get("delta", {}).get("text", "")
                            if text:
                                yield {"type": "delta", "text": text}
                        elif event_type == "message_delta":
                            usage = chunk.get("usage", {})
                            output_tokens = usage.get("output_tokens", 0)
                        elif event_type == "message_stop":
                            total = input_tokens + output_tokens
                            yield {"type": "done", "usage": {"total_tokens": total}}
                            return
                    except (json.JSONDecodeError, KeyError):
                        continue
    except Exception as exc:
        yield {"type": "error", "message": str(exc)}


# ---------------------------------------------------------------------------
# Orchestration core
# ---------------------------------------------------------------------------


async def orchestrate_stream(request: OrchestrateRequest) -> AsyncGenerator[str, None]:
    """Run relevance checks then stream all relevant personalities in parallel.

    Phases:
    1. Check limits for each personality
    2. Run relevance checks in parallel
    3. Stream all relevant personalities via asyncio.Queue
    4. Yield all_done when complete
    """
    conv_id = request.conversation_id
    active_personalities: list[PersonalityPayload] = []

    # Phase 1: Check limits
    for p in request.personalities:
        usage = await _get_usage(conv_id, p.id)
        if p.token_limit is not None and usage["tokens_used"] >= p.token_limit:
            yield _sse_event({"type": "limit_reached", "personality_id": p.id, "reason": "token_limit"})
            await _log_activity(conv_id, p.id, "limit_reached", json.dumps({"reason": "token_limit", "used": usage["tokens_used"], "limit": p.token_limit}))
            continue
        if p.message_limit is not None and usage["messages_sent"] >= p.message_limit:
            yield _sse_event({"type": "limit_reached", "personality_id": p.id, "reason": "message_limit"})
            await _log_activity(conv_id, p.id, "limit_reached", json.dumps({"reason": "message_limit", "used": usage["messages_sent"], "limit": p.message_limit}))
            continue
        active_personalities.append(p)

    if not active_personalities:
        yield _sse_event({"type": "all_done"})
        return

    # Phase 1b: URL preprocessing
    enriched_message = request.message_content
    url_previews: list[dict] = []
    try:
        enriched_message, url_previews = await preprocess_urls(request.message_content)
        if url_previews:
            yield _sse_event({"type": "url_previews", "previews": url_previews})
    except Exception:
        pass  # URL preprocessing failure should not block

    # Phase 2: Relevance checks in parallel
    rel_model = request.relevance_model or "gpt-4o-mini"
    rel_provider = request.relevance_provider or "openai"
    rel_api_key = request.relevance_api_key or request.api_keys.get(rel_provider, "")

    async def _check_one(p: PersonalityPayload) -> tuple[PersonalityPayload, bool]:
        if p.id in request.mentioned_ids or "all" in request.mentioned_ids:
            return (p, True)
        result = await check_relevance(
            personality={"name": p.name, "system_prompt_raw": p.system_prompt_raw},
            message=enriched_message,
            api_key=rel_api_key,
            provider=rel_provider,
            model=rel_model,
            sensitivity=p.sensitivity,
        )
        return (p, result)

    relevance_tasks = [_check_one(p) for p in active_personalities]
    results = await asyncio.gather(*relevance_tasks, return_exceptions=True)

    relevant: list[PersonalityPayload] = []
    for result in results:
        if isinstance(result, Exception):
            # If we can't determine which personality, skip
            continue
        p, is_relevant = result
        yield _sse_event({"type": "relevance_result", "personality_id": p.id, "relevant": is_relevant})
        await _log_activity(conv_id, p.id, "relevance_check", json.dumps({"relevant": is_relevant}))
        if is_relevant:
            relevant.append(p)

    if not relevant:
        yield _sse_event({"type": "all_done"})
        return

    # Phase 3: Stream all relevant personalities in parallel
    queue: asyncio.Queue[dict] = asyncio.Queue()

    async def stream_personality(p: PersonalityPayload) -> None:
        try:
            api_key = request.api_keys.get(p.provider, "")
            system_prompt = p.system_prompt_refined or p.system_prompt_raw or ""

            # Load knowledge attachments for this personality
            try:
                kb_db = await get_db()
                try:
                    cursor = await kb_db.execute(
                        "SELECT name, content FROM knowledge_attachments WHERE personality_id = ? ORDER BY created_at",
                        (p.id,),
                    )
                    knowledge_rows = await cursor.fetchall()
                    knowledge_items = [{"name": row[0], "content": row[1]} for row in knowledge_rows]
                finally:
                    await kb_db.close()

                if knowledge_items:
                    system_prompt, was_truncated = build_system_prompt(system_prompt, knowledge_items)
                    if was_truncated:
                        await queue.put({"type": "knowledge_truncated", "personality_id": p.id})
            except Exception:
                pass  # Knowledge loading failure should not block streaming

            chat_req = ChatStreamRequest(
                conversation_id=conv_id,
                message_content=enriched_message,
                personality_id=p.id,
                provider=p.provider,
                model=p.model,
                system_prompt=system_prompt,
                api_key=api_key,
                history=request.history,
            )

            if p.provider == "openai":
                gen = _stream_openai_with_usage(chat_req)
            else:
                gen = _stream_anthropic_with_usage(chat_req)

            total_tokens = 0
            async for event in gen:
                event["personality_id"] = p.id
                if event["type"] == "done":
                    total_tokens = event.get("usage", {}).get("total_tokens", 0)
                await queue.put(event)

            # Update usage after stream completes
            await _update_usage(conv_id, p.id, total_tokens, 1)
            await _log_activity(conv_id, p.id, "stream_done", json.dumps({"tokens": total_tokens}))

        except Exception as exc:
            await queue.put({"type": "error", "personality_id": p.id, "message": str(exc)})
            await _log_activity(conv_id, p.id, "error", str(exc))

        # Signal this personality is done
        await queue.put({"type": "_personality_done", "personality_id": p.id})

    tasks = [asyncio.create_task(stream_personality(p)) for p in relevant]

    done_count = 0
    while done_count < len(relevant):
        event = await queue.get()
        if event["type"] == "_personality_done":
            done_count += 1
            continue
        yield _sse_event(event)

    # Phase 4: All done
    yield _sse_event({"type": "all_done"})

    # Ensure tasks are cleaned up
    for task in tasks:
        if not task.done():
            task.cancel()


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/orchestrate")
async def orchestrate(request: OrchestrateRequest):
    """Stream multiplexed SSE events for multi-personality orchestration."""
    return StreamingResponse(
        orchestrate_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
