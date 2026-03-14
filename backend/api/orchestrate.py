"""Multiplexed SSE orchestration endpoint for multi-agent chat."""

import asyncio
import json
import re
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator, Callable

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from api.chat import HistoryMessage, ChatStreamRequest, _sse_event
from db.database import get_db
from services.crawl import crawl_url
from services.mcp_manager import mcp_manager, mcp_tools_to_anthropic, mcp_tools_to_openai
from services.relevance import check_relevance, check_inter_reply_relevance

MAX_TOOL_ROUNDS = 5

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
    relevancy: float = 0.5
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
    max_inter_replies: int = 1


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
# Tool-use streaming helpers
# ---------------------------------------------------------------------------


async def _stream_openai_with_tools(
    request: ChatStreamRequest,
    tools: list[dict],
    tool_executor: Callable,
) -> AsyncGenerator[dict, None]:
    """Stream OpenAI with tool-use support. Handles tool call rounds up to MAX_TOOL_ROUNDS."""
    messages = [
        {"role": "system", "content": request.system_prompt},
        *[{"role": m.role, "content": m.content} for m in request.history],
    ]
    total_tokens = 0

    for round_num in range(MAX_TOOL_ROUNDS):
        tool_calls_accum: dict[int, dict] = {}  # index -> {id, name, arguments}
        has_tool_calls = False

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                body = {
                    "model": request.model,
                    "messages": messages,
                    "stream": True,
                    "stream_options": {"include_usage": True},
                    "tools": tools,
                }
                async with client.stream(
                    "POST",
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {request.api_key}"},
                    json=body,
                ) as resp:
                    async for line in resp.aiter_lines():
                        line = line.strip()
                        if not line.startswith("data:"):
                            continue
                        payload = line[len("data:"):].strip()
                        if payload == "[DONE]":
                            break
                        try:
                            chunk = json.loads(payload)
                            usage = chunk.get("usage")
                            if usage:
                                total_tokens = usage.get("total_tokens", 0)
                            choice = chunk.get("choices", [{}])[0]
                            delta = choice.get("delta", {})
                            finish_reason = choice.get("finish_reason")

                            # Accumulate tool calls
                            tc_list = delta.get("tool_calls", [])
                            for tc in tc_list:
                                idx = tc.get("index", 0)
                                if idx not in tool_calls_accum:
                                    tool_calls_accum[idx] = {
                                        "id": tc.get("id", ""),
                                        "name": tc.get("function", {}).get("name", ""),
                                        "arguments": "",
                                    }
                                else:
                                    if tc.get("id"):
                                        tool_calls_accum[idx]["id"] = tc["id"]
                                    if tc.get("function", {}).get("name"):
                                        tool_calls_accum[idx]["name"] = tc["function"]["name"]
                                tool_calls_accum[idx]["arguments"] += tc.get("function", {}).get("arguments", "")

                            # Text content
                            text = delta.get("content")
                            if text:
                                yield {"type": "delta", "text": text}

                            if finish_reason == "tool_calls":
                                has_tool_calls = True

                        except (json.JSONDecodeError, IndexError, KeyError):
                            continue
        except Exception as exc:
            yield {"type": "error", "message": str(exc)}
            return

        if not has_tool_calls or not tool_calls_accum:
            # No tool calls -- done
            yield {"type": "done", "usage": {"total_tokens": total_tokens}}
            return

        # Execute tool calls and build assistant + tool messages
        assistant_tool_calls = []
        for idx in sorted(tool_calls_accum.keys()):
            tc = tool_calls_accum[idx]
            assistant_tool_calls.append({
                "id": tc["id"],
                "type": "function",
                "function": {"name": tc["name"], "arguments": tc["arguments"]},
            })

        messages.append({"role": "assistant", "tool_calls": assistant_tool_calls})

        for tc_msg in assistant_tool_calls:
            tc_name = tc_msg["function"]["name"]
            try:
                tc_args = json.loads(tc_msg["function"]["arguments"])
            except json.JSONDecodeError:
                tc_args = {}

            yield {"type": "tool_use", "tool_name": tc_name, "tool_input": tc_args}

            try:
                result = await tool_executor(tc_name, tc_args)
                result_str = str(result)
            except Exception as exc:
                result_str = f"Error: {exc}"
                yield {"type": "tool_error", "tool_name": tc_name, "error": str(exc)}

            yield {"type": "tool_result", "tool_name": tc_name, "result_preview": result_str[:200]}
            messages.append({
                "role": "tool",
                "tool_call_id": tc_msg["id"],
                "content": result_str,
            })

    # Reached max rounds
    yield {"type": "done", "usage": {"total_tokens": total_tokens}}


async def _stream_anthropic_with_tools(
    request: ChatStreamRequest,
    tools: list[dict],
    tool_executor: Callable,
) -> AsyncGenerator[dict, None]:
    """Stream Anthropic with tool-use support. Handles tool call rounds up to MAX_TOOL_ROUNDS."""
    messages = [{"role": m.role, "content": m.content} for m in request.history]
    input_tokens = 0
    output_tokens = 0

    for round_num in range(MAX_TOOL_ROUNDS):
        # Track tool use blocks in this response
        current_tool_id = None
        current_tool_name = None
        current_tool_json = ""
        tool_use_blocks: list[dict] = []  # accumulated tool calls
        text_blocks: list[str] = []
        stop_reason = None

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                body = {
                    "model": request.model,
                    "max_tokens": 4096,
                    "system": request.system_prompt,
                    "messages": messages,
                    "stream": True,
                    "tools": tools,
                }
                async with client.stream(
                    "POST",
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": request.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json=body,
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

                            elif event_type == "content_block_start":
                                block = chunk.get("content_block", {})
                                if block.get("type") == "tool_use":
                                    current_tool_id = block.get("id", "")
                                    current_tool_name = block.get("name", "")
                                    current_tool_json = ""

                            elif event_type == "content_block_delta":
                                delta = chunk.get("delta", {})
                                delta_type = delta.get("type", "")
                                if delta_type == "text_delta":
                                    text = delta.get("text", "")
                                    if text:
                                        yield {"type": "delta", "text": text}
                                        text_blocks.append(text)
                                elif delta_type == "input_json_delta":
                                    current_tool_json += delta.get("partial_json", "")

                            elif event_type == "content_block_stop":
                                if current_tool_name:
                                    try:
                                        tool_input = json.loads(current_tool_json)
                                    except json.JSONDecodeError:
                                        tool_input = {}
                                    tool_use_blocks.append({
                                        "id": current_tool_id,
                                        "name": current_tool_name,
                                        "input": tool_input,
                                    })
                                    yield {"type": "tool_use", "tool_name": current_tool_name, "tool_input": tool_input}
                                    current_tool_name = None
                                    current_tool_id = None
                                    current_tool_json = ""

                            elif event_type == "message_delta":
                                usage = chunk.get("usage", {})
                                output_tokens = usage.get("output_tokens", 0)
                                stop_reason = chunk.get("delta", {}).get("stop_reason")

                            elif event_type == "message_stop":
                                pass  # handled below

                        except (json.JSONDecodeError, KeyError):
                            continue
        except Exception as exc:
            yield {"type": "error", "message": str(exc)}
            return

        if not tool_use_blocks or stop_reason != "tool_use":
            # No tool use -- done
            total = input_tokens + output_tokens
            yield {"type": "done", "usage": {"total_tokens": total}}
            return

        # Build assistant content blocks and execute tools
        assistant_content = []
        for text in text_blocks:
            assistant_content.append({"type": "text", "text": text})
        for tb in tool_use_blocks:
            assistant_content.append({
                "type": "tool_use",
                "id": tb["id"],
                "name": tb["name"],
                "input": tb["input"],
            })

        messages.append({"role": "assistant", "content": assistant_content})

        # Execute tools and build tool_result content
        tool_results = []
        for tb in tool_use_blocks:
            try:
                result = await tool_executor(tb["name"], tb["input"])
                result_str = str(result)
            except Exception as exc:
                result_str = f"Error: {exc}"
                yield {"type": "tool_error", "tool_name": tb["name"], "error": str(exc)}

            yield {"type": "tool_result", "tool_name": tb["name"], "result_preview": result_str[:200]}
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tb["id"],
                "content": result_str,
            })

        messages.append({"role": "user", "content": tool_results})

    # Reached max rounds
    total = input_tokens + output_tokens
    yield {"type": "done", "usage": {"total_tokens": total}}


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
            relevancy=p.relevancy,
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
        yield _sse_event({"type": "relevance_result", "personality_id": p.id, "personality_name": p.name, "relevant": is_relevant, "message_preview": enriched_message[:200]})
        await _log_activity(conv_id, p.id, "relevance_check", json.dumps({"relevant": is_relevant}))
        if is_relevant:
            relevant.append(p)

    if not relevant:
        yield _sse_event({"type": "all_done"})
        return

    # Phase 3: Stream all relevant personalities in parallel
    queue: asyncio.Queue[dict] = asyncio.Queue()

    # Shared dict to collect personality responses for inter-reply evaluation
    personality_responses: dict[str, str] = {}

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

            # Load MCP configs for this personality
            mcp_configs = []
            try:
                mcp_db = await get_db()
                try:
                    cursor = await mcp_db.execute(
                        "SELECT id, name, command, args, env FROM mcp_servers WHERE personality_id = ? AND enabled = 1",
                        (p.id,),
                    )
                    mcp_rows = await cursor.fetchall()
                    for row in mcp_rows:
                        mcp_configs.append({
                            "id": row["id"],
                            "name": row["name"],
                            "command": row["command"],
                            "args": json.loads(row["args"]),
                            "env": json.loads(row["env"]),
                        })
                finally:
                    await mcp_db.close()
            except Exception:
                pass  # MCP config loading failure should not block

            gen = None
            if mcp_configs:
                try:
                    # Collect tools from all MCP servers
                    all_tools = []
                    config_map: dict[str, dict] = {}  # tool_name -> config
                    for cfg in mcp_configs:
                        tools = await mcp_manager.get_tools(p.id, cfg)
                        for t in tools:
                            config_map[t.name] = cfg
                        if p.provider == "openai":
                            all_tools.extend(mcp_tools_to_openai(tools))
                        else:
                            all_tools.extend(mcp_tools_to_anthropic(tools))

                    async def tool_executor(tool_name: str, arguments: dict) -> str:
                        cfg = config_map.get(tool_name)
                        if not cfg:
                            return f"Error: Unknown tool {tool_name}"
                        return await mcp_manager.call_tool(p.id, cfg, tool_name, arguments)

                    if p.provider == "openai":
                        gen = _stream_openai_with_tools(chat_req, all_tools, tool_executor)
                    else:
                        gen = _stream_anthropic_with_tools(chat_req, all_tools, tool_executor)
                except Exception as exc:
                    await queue.put({"type": "tool_error", "personality_id": p.id, "error": str(exc)})
                    # Fall back to streaming without tools

            if gen is None:
                if p.provider == "openai":
                    gen = _stream_openai_with_usage(chat_req)
                else:
                    gen = _stream_anthropic_with_usage(chat_req)

            total_tokens = 0
            accumulated_text = ""
            async for event in gen:
                event["personality_id"] = p.id
                if event["type"] == "delta" and event.get("text"):
                    accumulated_text += event["text"]
                if event["type"] == "done":
                    total_tokens = event.get("usage", {}).get("total_tokens", 0)
                await queue.put(event)
            # Store accumulated response for inter-reply evaluation
            personality_responses[p.id] = accumulated_text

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

    # Phase 3.5: Inter-reply loop
    if request.max_inter_replies > 0 and len(relevant) > 1:
        # Build a name->personality map for quick lookups
        personality_map: dict[str, PersonalityPayload] = {p.id: p for p in relevant}
        personality_name_map: dict[str, str] = {p.id: p.name for p in relevant}

        # Track which responses to evaluate (start with Phase 3 responses)
        current_round_responses: dict[str, str] = dict(personality_responses)

        for inter_round in range(request.max_inter_replies):
            new_responses: dict[str, str] = {}
            replied_this_round: set[str] = set()

            # For each response from the previous round, check if any OTHER personality should reply
            for trigger_pid, trigger_msg in current_round_responses.items():
                if not trigger_msg:
                    continue
                trigger_name = personality_name_map.get(trigger_pid, "Unknown")

                for candidate in relevant:
                    # Skip self-replies and already-replied-this-round
                    if candidate.id == trigger_pid or candidate.id in replied_this_round:
                        continue

                    should_reply = await check_inter_reply_relevance(
                        personality={"name": candidate.name, "system_prompt_raw": candidate.system_prompt_raw},
                        trigger_personality_name=trigger_name,
                        trigger_message=trigger_msg,
                        original_user_message=enriched_message,
                        api_key=rel_api_key,
                        provider=rel_provider,
                        model=rel_model,
                    )

                    if not should_reply:
                        continue

                    replied_this_round.add(candidate.id)

                    # Emit inter_reply_start event
                    yield _sse_event({
                        "type": "inter_reply_start",
                        "personality_id": candidate.id,
                        "replying_to_personality_id": trigger_pid,
                    })

                    # Stream the inter-reply using a queue-based approach
                    inter_queue: asyncio.Queue[dict] = asyncio.Queue()

                    async def stream_inter_reply(
                        p: PersonalityPayload = candidate,
                        t_name: str = trigger_name,
                        t_msg: str = trigger_msg,
                        q: asyncio.Queue = inter_queue,
                    ) -> None:
                        try:
                            api_key = request.api_keys.get(p.provider, "")
                            system_prompt = p.system_prompt_refined or p.system_prompt_raw or ""
                            system_prompt += (
                                f"\n\nYou are replying to {t_name}'s message in a group conversation. "
                                "Only reply if you have something meaningful to add. Be concise."
                            )

                            # Build history with the trigger message as context
                            inter_history = list(request.history) + [
                                HistoryMessage(role="assistant", content=f"[{t_name}]: {t_msg}"),
                            ]

                            chat_req = ChatStreamRequest(
                                conversation_id=conv_id,
                                message_content=enriched_message,
                                personality_id=p.id,
                                provider=p.provider,
                                model=p.model,
                                system_prompt=system_prompt,
                                api_key=api_key,
                                history=inter_history,
                            )

                            # No MCP tools for inter-replies (keep it simple)
                            if p.provider == "openai":
                                gen = _stream_openai_with_usage(chat_req)
                            else:
                                gen = _stream_anthropic_with_usage(chat_req)

                            total_tokens = 0
                            accumulated = ""
                            async for event in gen:
                                event["personality_id"] = p.id
                                if event["type"] == "delta" and event.get("text"):
                                    accumulated += event["text"]
                                if event["type"] == "done":
                                    total_tokens = event.get("usage", {}).get("total_tokens", 0)
                                await q.put(event)

                            # Store for potential next round
                            new_responses[p.id] = accumulated
                            personality_responses[p.id] = accumulated

                            # Update usage
                            await _update_usage(conv_id, p.id, total_tokens, 1)
                            await _log_activity(conv_id, p.id, "inter_reply_done", json.dumps({"tokens": total_tokens, "replying_to": t_name}))

                        except Exception as exc:
                            await q.put({"type": "error", "personality_id": p.id, "message": str(exc)})

                        await q.put({"type": "_personality_done", "personality_id": p.id})

                    inter_task = asyncio.create_task(stream_inter_reply())

                    # Drain the inter-reply queue
                    while True:
                        event = await inter_queue.get()
                        if event["type"] == "_personality_done":
                            break
                        yield _sse_event(event)

                    # Ensure task cleanup
                    if not inter_task.done():
                        inter_task.cancel()

            if not replied_this_round:
                break  # No inter-replies triggered, stop early

            # Next round evaluates this round's new responses
            current_round_responses = new_responses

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
