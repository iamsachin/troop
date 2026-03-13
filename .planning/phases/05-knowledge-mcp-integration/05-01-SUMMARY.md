---
phase: 05-knowledge-mcp-integration
plan: 01
subsystem: api
tags: [crawl4ai, knowledge, url-preprocessing, sqlite, mcp]

# Dependency graph
requires:
  - phase: 04-multi-agent-orchestration
    provides: orchestrate_stream, personalities table, SSE event pattern
provides:
  - knowledge_attachments and mcp_servers DB tables
  - Crawl4AI crawl service (HTTP strategy)
  - Knowledge attachment CRUD API
  - Knowledge injection into personality system prompts
  - URL preprocessing in orchestrator (auto-detect and crawl)
affects: [05-knowledge-mcp-integration, 06-polish]

# Tech tracking
tech-stack:
  added: [crawl4ai, mcp]
  patterns: [knowledge section headers in system prompt, URL content appending with markers]

key-files:
  created:
    - backend/services/crawl.py
    - backend/api/knowledge.py
    - backend/tests/test_knowledge.py
    - backend/tests/test_url_preprocess.py
  modified:
    - backend/db/migrations.py
    - backend/api/orchestrate.py
    - backend/main.py
    - backend/requirements.txt

key-decisions:
  - "Crawl4AI uses AsyncHTTPCrawlerStrategy (no Playwright/browser dependency)"
  - "Knowledge injection uses section headers (--- KNOWLEDGE: name ---) for clear delineation"
  - "URL preprocessing limited to 3 URLs max, 5000 chars per URL to prevent context bloat"
  - "Failed URL crawls do not block message delivery (graceful degradation)"
  - "mcp_servers table created proactively for Plan 02"

patterns-established:
  - "Knowledge section wrapping: --- KNOWLEDGE: {name} --- / --- END KNOWLEDGE ---"
  - "URL content wrapping: --- Fetched from {url} --- / --- END ---"
  - "Truncation from end (newest items truncated first) when exceeding limits"

requirements-completed: [PERS-05, CHAT-11]

# Metrics
duration: 6min
completed: 2026-03-13
---

# Phase 5 Plan 01: Knowledge Backend Foundation Summary

**Knowledge attachment CRUD with Crawl4AI extraction, system prompt injection, and auto URL preprocessing in orchestrator**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-13T15:40:36Z
- **Completed:** 2026-03-13T15:46:58Z
- **Tasks:** 2
- **Files modified:** 8

## Accomplishments
- Knowledge attachments persist in SQLite with full CRUD (create text/url/file, list, delete, refresh)
- Per-personality limits enforced: max 10 attachments, max 100K total characters
- URLs in user messages auto-detected and crawled before routing to personalities
- Knowledge content injected into personality system prompts with clear section headers
- Cascade deletion: personality deletion removes all associated knowledge attachments

## Task Commits

Each task was committed atomically:

1. **Task 1: DB schema, crawl service, and knowledge CRUD API** - `1a0ad30` (test) + `b2596a4` (feat)
2. **Task 2: Knowledge injection and URL preprocessing** - `bdf3d1f` (test) + `912d6f9` (feat)

_TDD tasks have RED (test) + GREEN (feat) commits_

## Files Created/Modified
- `backend/services/crawl.py` - Crawl4AI wrapper with crawl_url() and extract_file()
- `backend/api/knowledge.py` - Knowledge attachment CRUD endpoints (create, list, delete, refresh)
- `backend/db/migrations.py` - Added knowledge_attachments and mcp_servers tables
- `backend/api/orchestrate.py` - Added build_system_prompt(), preprocess_urls(), knowledge injection in streaming
- `backend/main.py` - Registered knowledge router
- `backend/requirements.txt` - Added crawl4ai and mcp dependencies
- `backend/tests/test_knowledge.py` - 10 tests for knowledge CRUD and crawl service
- `backend/tests/test_url_preprocess.py` - 10 tests for URL preprocessing and knowledge injection

## Decisions Made
- Used AsyncHTTPCrawlerStrategy (not Playwright) for Crawl4AI to avoid browser dependency
- Knowledge sections use clear markers for LLM context separation
- URL preprocessing caps at 3 URLs and 5000 chars per URL to prevent context window bloat
- mcp_servers table created now to avoid touching migrations in Plan 02
- Truncation strategy: remove newest knowledge items first when exceeding max_chars

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Personality creation endpoint requires trailing slash in tests (307 redirect without it) - matched existing test patterns

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Knowledge backend fully operational for Plan 02 (MCP server integration)
- mcp_servers table already created and ready
- crawl4ai and mcp packages installed

---
*Phase: 05-knowledge-mcp-integration*
*Completed: 2026-03-13*
