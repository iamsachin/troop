---
phase: 04-multi-agent-orchestration
plan: 01
subsystem: api
tags: [fastapi, sse, asyncio, orchestration, relevance, sqlite]

# Dependency graph
requires:
  - phase: 03-single-agent-streaming
    provides: SSE streaming endpoint pattern, chat.py stream_openai/stream_anthropic
provides:
  - Multiplexed SSE orchestration endpoint at /api/chat/orchestrate
  - Relevance checking service with LLM-based evaluation
  - Conversation-personality usage tracking tables
  - Personality activity log table
  - Settings CRUD endpoint
  - Toggle endpoint for enabling/disabling personalities per project
affects: [04-multi-agent-orchestration, frontend-orchestration, activity-panel]

# Tech tracking
tech-stack:
  added: []
  patterns: [asyncio.Queue multiplexed SSE, parallel relevance with asyncio.gather, fail-open relevance, sensitivity threshold mapping]

key-files:
  created:
    - backend/api/orchestrate.py
    - backend/api/settings.py
    - backend/services/relevance.py
    - backend/services/__init__.py
    - backend/tests/test_orchestrate.py
  modified:
    - backend/db/migrations.py
    - backend/api/personalities.py
    - backend/api/projects.py
    - backend/main.py
    - backend/tests/test_personalities.py
    - backend/tests/test_projects.py

key-decisions:
  - "Sensitivity maps to threshold as (1.0 - sensitivity): higher sensitivity = lower threshold = responds more often"
  - "Fail-open on relevance check errors: if relevance check fails, personality defaults to relevant"
  - "asyncio.Queue pattern for multiplexed streaming: each personality pushes events to shared queue"
  - "Usage tracking uses UPSERT (ON CONFLICT DO UPDATE) for atomic counter increments"
  - "@all in mentioned_ids bypasses relevance for all personalities"

patterns-established:
  - "Multiplexed SSE: single connection, events tagged with personality_id, _personality_done sentinel for completion tracking"
  - "Settings CRUD: key-value store with UPSERT pattern for app-wide configuration"
  - "Toggle endpoint: PUT .../toggle with {enabled: bool} body for on/off state"

requirements-completed: [CHAT-04, CHAT-09, PERS-07, PERS-08]

# Metrics
duration: 12min
completed: 2026-03-12
---

# Phase 4 Plan 01: Backend Orchestration Summary

**Multiplexed SSE orchestration endpoint with parallel relevance checking, per-personality error isolation, and usage/limit tracking**

## Performance

- **Duration:** 12 min
- **Started:** 2026-03-12T17:14:48Z
- **Completed:** 2026-03-12T17:26:42Z
- **Tasks:** 2
- **Files modified:** 11

## Accomplishments
- Orchestrate endpoint accepts multi-personality request and streams multiplexed SSE events with personality-tagged events
- Relevance checks run in parallel via asyncio.gather with sensitivity-based thresholds (fail-open on error)
- Mentioned personalities and @all bypass relevance checks entirely
- Error in one personality stream yields error event without stopping others (asyncio.Queue pattern)
- Token/message usage tracked in conversation_personality_usage table with UPSERT
- Limit-exceeded personalities are skipped with limit_reached event before streaming phase
- Activity events logged to personality_activity_log table (relevance_check, stream_done, error, limit_reached)
- Settings endpoint stores/retrieves relevance checker model config
- 24 orchestration tests covering all edge cases, 80 total tests pass

## Task Commits

Each task was committed atomically:

1. **Task 1: Schema migrations + relevance service + orchestrate endpoint** - `7d3f3cc` (feat)
2. **Task 2: Test coverage for orchestration** - `f6572c7` (test)

_Note: TDD task had RED tests committed in prior git history (1ac0c07), GREEN implementation in 7d3f3cc_

## Files Created/Modified
- `backend/api/orchestrate.py` - Multiplexed SSE orchestration endpoint with limit checking, relevance routing, parallel streaming
- `backend/api/settings.py` - Settings CRUD endpoint (GET/PUT) for key-value configuration
- `backend/services/relevance.py` - LLM-based relevance checking with sensitivity threshold
- `backend/services/__init__.py` - Package init
- `backend/db/migrations.py` - Phase 4 schema: sensitivity/limit columns, usage and activity_log tables
- `backend/api/personalities.py` - Added sensitivity, token_limit, message_limit fields to CRUD
- `backend/api/projects.py` - Added enabled field to project_personalities, toggle endpoint
- `backend/main.py` - Registered orchestrate and settings routers
- `backend/tests/test_orchestrate.py` - 24 tests for orchestration, relevance, limits, usage, settings
- `backend/tests/test_personalities.py` - Fixed pre-existing talkativeness range test values
- `backend/tests/test_projects.py` - Fixed pre-existing talkativeness_override range test value

## Decisions Made
- Sensitivity maps to threshold as `1.0 - sensitivity`: sensitivity=1.0 means threshold=0.0 (always relevant), sensitivity=0.0 means threshold=1.0 (only perfectly relevant)
- Fail-open design: if relevance check raises any exception, personality defaults to relevant (prevents silent failures)
- asyncio.Queue pattern for multiplexed streaming: each personality task pushes events, main loop consumes and yields SSE
- `_personality_done` sentinel event used internally for counting completions (never yielded to client)
- Usage counters use UPSERT (INSERT ON CONFLICT DO UPDATE) for atomic increments
- `@all` in mentioned_ids treated as a special token bypassing relevance for all personalities

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed pre-existing talkativeness test values**
- **Found during:** Task 1 (running full test suite)
- **Issue:** Existing tests used integer talkativeness values (1, 2) but schema now enforces 0.0-1.0 REAL range
- **Fix:** Updated test_personalities.py default check from 1 to 0.5, all_fields test from 2 to 0.8; Updated test_projects.py override from 2 to 0.8
- **Files modified:** backend/tests/test_personalities.py, backend/tests/test_projects.py
- **Verification:** All 80 tests pass
- **Committed in:** 7d3f3cc (part of Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Pre-existing test values incompatible with float range validation. Trivial fix.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Orchestration backend complete, ready for frontend integration (04-02)
- Multiplexed SSE event format defined and tested
- Usage tracking and activity log schemas in place for activity panel UI

---
*Phase: 04-multi-agent-orchestration*
*Completed: 2026-03-12*
