---
phase: 05-knowledge-mcp-integration
plan: 02
subsystem: api
tags: [mcp, tool-use, streaming, sse, sqlite]

# Dependency graph
requires:
  - phase: 05-knowledge-mcp-integration
    provides: mcp_servers table, knowledge_attachments table, orchestrate_stream
provides:
  - MCP server configuration CRUD API
  - McpManager service for lazy MCP client session management
  - Tool format conversion (Anthropic and OpenAI)
  - Tool-use streaming loop with multi-round support
  - tool_use, tool_result, tool_error SSE events
affects: [06-polish]

# Tech tracking
tech-stack:
  added: []
  patterns: [tool-use streaming loop, lazy MCP session init, tool format conversion]

key-files:
  created:
    - backend/api/mcp_config.py
    - backend/services/mcp_manager.py
    - backend/tests/test_mcp_config.py
    - backend/tests/test_tool_use.py
  modified:
    - backend/api/orchestrate.py
    - backend/main.py

key-decisions:
  - "Tool-use functions separate from usage-only functions to keep backward compatibility"
  - "MCP session cache key combines personality_id and config id for multi-server support"
  - "Tool executor errors return error string to LLM instead of crashing stream"
  - "Max 5 tool call rounds per message prevents infinite loops"

patterns-established:
  - "Tool-use streaming pattern: accumulate tool calls from chunks, execute, feed results back"
  - "asynccontextmanager mock pattern for httpx stream testing"

requirements-completed: [PERS-06]

# Metrics
duration: 6min
completed: 2026-03-13
---

# Phase 5 Plan 02: MCP Server Integration Summary

**MCP config CRUD API, lazy session management, and tool-use streaming loop with multi-round support for both OpenAI and Anthropic**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-13T15:49:54Z
- **Completed:** 2026-03-13T15:56:28Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- MCP server configurations persist in SQLite per personality with full CRUD
- McpManager lazily initializes MCP client sessions via stdio_client
- Tool definitions converted to both OpenAI function and Anthropic tool formats
- Tool-use streaming loop detects tool calls in streaming chunks, executes via MCP, feeds results back
- SSE events (tool_use, tool_result, tool_error) emitted for frontend indicators
- Max 5 tool call rounds prevents infinite tool loops
- MCP failures handled gracefully without crashing the orchestrator

## Task Commits

Each task was committed atomically:

1. **Task 1: MCP config CRUD API and MCP manager service** - `3f625fb` (test) + `c360c86` (feat)
2. **Task 2: Tool-use streaming loop in orchestrator** - `ba690d7` (test) + `4fbce83` (feat)

_TDD tasks have RED (test) + GREEN (feat) commits_

## Files Created/Modified
- `backend/api/mcp_config.py` - MCP server configuration CRUD endpoints (create, list, update, delete)
- `backend/services/mcp_manager.py` - McpManager class with lazy session init, tool listing, tool calling, format conversion
- `backend/api/orchestrate.py` - Added _stream_openai_with_tools, _stream_anthropic_with_tools, MCP config loading in stream_personality
- `backend/main.py` - Registered mcp_config_router at /api/mcp
- `backend/tests/test_mcp_config.py` - 8 tests for CRUD and tool format conversion
- `backend/tests/test_tool_use.py` - 7 tests for tool-use streaming loop

## Decisions Made
- Tool-use streaming functions kept separate from usage-only functions for backward compatibility
- MCP session cache key uses personality_id:config_id for multi-server support per personality
- Tool executor errors caught and sent as error string result back to LLM rather than crashing
- Anthropic tool results sent as user message with tool_result content blocks (per Anthropic API spec)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- httpx AsyncClient.stream() returns a context manager, not coroutine -- required asynccontextmanager mock pattern in tests

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- MCP integration complete, personalities can use MCP tools during conversations
- Frontend can show tool-use indicators via SSE events
- Ready for Phase 6 polish

---
*Phase: 05-knowledge-mcp-integration*
*Completed: 2026-03-13*
