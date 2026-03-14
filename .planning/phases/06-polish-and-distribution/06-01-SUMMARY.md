---
phase: 06-polish-and-distribution
plan: 01
subsystem: api
tags: [fts5, search, export, message-editing, sqlite-triggers]

requires:
  - phase: 03-streaming-chat
    provides: conversations and messages tables, message CRUD endpoints
  - phase: 04-multi-agent-orchestration
    provides: conversation_personality_usage table
provides:
  - PATCH message endpoint for editing user messages
  - DELETE messages-after-timestamp endpoint for conversation branching
  - FTS5 search_index with auto-sync triggers on messages and conversations
  - GET /api/search endpoint with snippet extraction
  - GET /api/conversations/{id}/export markdown export
affects: [06-02, 06-03]

tech-stack:
  added: [fts5]
  patterns: [fts5-trigger-sync, snippet-extraction, markdown-export]

key-files:
  created:
    - backend/api/search.py
    - backend/api/export.py
    - backend/tests/test_search.py
  modified:
    - backend/db/migrations.py
    - backend/api/conversations.py
    - backend/main.py
    - backend/tests/test_conversations.py

key-decisions:
  - "FTS5 triggers auto-sync search_index on insert/update/delete for both messages and conversations"
  - "conversations_fts_delete uses BEFORE DELETE to clean up before CASCADE removes messages"
  - "Search escapes special chars by wrapping query in double quotes for FTS5 safety"
  - "Export added as separate router (export.py) for clean separation from conversation CRUD"

patterns-established:
  - "FTS5 trigger pattern: DELETE old + INSERT new on UPDATE for content sync"
  - "PlainTextResponse with media_type=text/markdown for export endpoints"

requirements-completed: [CHAT-10, UIUX-05, UIUX-06]

duration: 6min
completed: 2026-03-14
---

# Phase 6 Plan 1: Backend Polish Endpoints Summary

**FTS5 full-text search with auto-sync triggers, message edit/delete endpoints, and markdown conversation export**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-14T10:25:21Z
- **Completed:** 2026-03-14T10:31:01Z
- **Tasks:** 1 (TDD: RED + GREEN)
- **Files modified:** 7

## Accomplishments
- FTS5 search_index virtual table with 6 auto-sync triggers covering messages and conversations
- PATCH message endpoint that validates user-only editing (rejects assistant messages with 400)
- DELETE messages-after-timestamp endpoint for conversation branching/regeneration
- Full-text search endpoint with FTS5 MATCH, snippet() extraction, and special character escaping
- Markdown export endpoint with personality name resolution and formatted output
- 13 new tests (4 conversation mutation + 9 search/export), all 133 total tests pass

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests** - `a71f762` (test)
2. **Task 1 GREEN: Implementation** - `af369d8` (feat)

## Files Created/Modified
- `backend/db/migrations.py` - FTS5 virtual table, 6 sync triggers, backfill logic
- `backend/api/conversations.py` - MessageUpdate model, PATCH message, DELETE messages-after endpoints
- `backend/api/search.py` - FTS5 search endpoint with snippet extraction and special char handling
- `backend/api/export.py` - Markdown conversation export with personality name lookup
- `backend/main.py` - Registered search and export routers
- `backend/tests/test_conversations.py` - 4 new message mutation tests
- `backend/tests/test_search.py` - 9 new tests for FTS5 sync, search, and export

## Decisions Made
- FTS5 triggers auto-sync search_index on insert/update/delete for both messages and conversations
- conversations_fts_delete uses BEFORE DELETE to clean up FTS entries before CASCADE removes child messages
- Search escapes FTS5 special characters by wrapping query in double quotes
- Export created as separate router (export.py) for clean separation from conversation CRUD
- Backfill checks row count to avoid duplicate inserts on re-run

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed URL encoding of + in timestamp query params**
- **Found during:** Task 1 GREEN (test_delete_messages_after)
- **Issue:** The `+` in ISO timestamp `+00:00` was URL-decoded as space in query string, causing all messages to match the `>` comparison
- **Fix:** Changed tests to use `params={"after": after_ts}` dict instead of manual URL interpolation, letting httpx handle proper URL encoding
- **Files modified:** backend/tests/test_conversations.py, backend/tests/test_search.py
- **Verification:** test_delete_messages_after passes, correctly keeps msg1 and removes msg2+msg3
- **Committed in:** af369d8 (Task 1 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Essential fix for correct timestamp handling in query parameters. No scope creep.

## Issues Encountered
None beyond the URL encoding fix documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Search and export API endpoints ready for Plan 02 (command palette/search UI) consumption
- Message editing endpoints ready for Plan 03 (inline editing UI)
- FTS5 index automatically maintained via triggers, no manual sync needed

---
*Phase: 06-polish-and-distribution*
*Completed: 2026-03-14*
