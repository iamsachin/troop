---
phase: 01-foundation-and-infrastructure
plan: 02
subsystem: backend, infra, ipc
tags: [fastapi, python, sqlite, aiosqlite, uvicorn, pyinstaller, tauri-sidecar, reqwest, ipc, health-polling]

# Dependency graph
requires:
  - phase: 01-01
    provides: "Tauri 2 desktop shell with Vue 3, placeholder Rust commands, connection store"
provides:
  - "Python FastAPI backend with health, echo, key-validation, shutdown endpoints"
  - "SQLite WAL database with auto-create and migrations"
  - "Tauri sidecar lifecycle: spawn, health proxy, proxy_request, graceful shutdown"
  - "useBackendHealth composable with start_backend, startup/connected/reconnect polling"
  - "PyInstaller build script with --onedir and uvicorn hidden imports"
  - "IPC test suite validating invoke contracts and connection store transitions"
affects: [01-03, 02-01, 02-02, 03-01]

# Tech tracking
tech-stack:
  added: [fastapi, uvicorn, aiosqlite, httpx, pydantic, pyinstaller, pytest, pytest-asyncio]
  patterns: [fastapi-lifespan-init, wal-mode-sqlite, sidecar-lifecycle-management, proxy-request-pattern, health-polling-with-startup-timeout]

key-files:
  created:
    - backend/main.py
    - backend/api/health.py
    - backend/api/keys.py
    - backend/api/ipc.py
    - backend/db/database.py
    - backend/db/migrations.py
    - backend/build.py
    - backend/requirements.txt
    - backend/pytest.ini
    - backend/tests/conftest.py
    - backend/tests/test_health.py
    - backend/tests/test_database.py
    - src/__tests__/ipc.test.ts
  modified:
    - src-tauri/src/lib.rs
    - src-tauri/Cargo.toml
    - src/composables/useBackendHealth.ts

key-decisions:
  - "Relaxed Python dependency version pins (>=) because Python 3.14 requires newer PyInstaller and Pydantic builds"
  - "Used reqwest blocking client for shutdown call in on_window_event (sync context cannot use async)"
  - "Separated startup/connected/reconnect polling intervals (1s/5s/2s) with 30s startup timeout"

patterns-established:
  - "Sidecar lifecycle: start_backend spawns process, stores child handle, logs stdout/stderr in background task"
  - "proxy_request: generic command forwarding arbitrary HTTP to Python backend"
  - "Graceful shutdown: POST /shutdown then kill child process on window destroy"
  - "Backend health polling with three phases: startup (1s), connected (5s), reconnecting (2s)"
  - "Test DB isolation: conftest.py overrides DB_PATH with tempfile before importing app modules"

requirements-completed: [FOUND-02, FOUND-03, FOUND-04, FOUND-05]

# Metrics
duration: 8min
completed: 2026-03-12
---

# Phase 1 Plan 02: Backend + Sidecar Summary

**Python FastAPI backend with SQLite WAL database, Tauri sidecar lifecycle with proxy_request, and 13 passing tests across backend and IPC contracts**

## Performance

- **Duration:** 8 min
- **Started:** 2026-03-11T18:54:27Z
- **Completed:** 2026-03-11T19:02:00Z
- **Tasks:** 2
- **Files modified:** 16

## Accomplishments
- FastAPI backend with health, echo, key-validation, and shutdown endpoints running on port 8008
- SQLite database auto-created at ~/.troop/troop.db with WAL mode and foreign keys
- Full Tauri sidecar lifecycle: spawn with stdout/stderr logging, health proxy, generic proxy_request, graceful shutdown
- useBackendHealth composable calls start_backend on mount then polls with startup/connected/reconnect intervals
- PyInstaller build script with --onedir mode and all uvicorn hidden imports
- 5 backend tests (health + database) and 8 frontend IPC tests all passing

## Task Commits

Each task was committed atomically:

1. **Task 1: Create Python FastAPI backend with health endpoint, SQLite WAL database, and test infrastructure** - `d541384` (feat)
2. **Task 2: Wire Tauri sidecar lifecycle, connect Vue health polling, and create IPC test** - `86ac473` (feat)

## Files Created/Modified
- `backend/main.py` - FastAPI app with lifespan, CORS, routers, --port arg, /shutdown endpoint
- `backend/api/health.py` - GET /health returning status and version
- `backend/api/keys.py` - POST /api/keys/validate for OpenAI and Anthropic key testing via httpx
- `backend/api/ipc.py` - POST /api/echo for IPC chain verification
- `backend/db/database.py` - aiosqlite connection with WAL mode, foreign keys, Row factory
- `backend/db/migrations.py` - init_db creates settings table
- `backend/build.py` - PyInstaller --onedir build script with target triple naming
- `backend/requirements.txt` - All Python dependencies with relaxed version pins
- `backend/pytest.ini` - asyncio_mode = auto
- `backend/tests/conftest.py` - Temp DB fixture, async test client
- `backend/tests/test_health.py` - Health endpoint tests
- `backend/tests/test_database.py` - WAL mode, foreign keys, settings table tests
- `src-tauri/src/lib.rs` - Full sidecar lifecycle, proxy_request, graceful shutdown
- `src-tauri/Cargo.toml` - Added reqwest blocking feature
- `src/composables/useBackendHealth.ts` - start_backend + health polling with three-phase intervals
- `src/__tests__/ipc.test.ts` - 8 tests for invoke contracts and connection store transitions

## Decisions Made
- Relaxed Python dependency version pins from exact (==) to minimum (>=) because Python 3.14 on this machine requires newer PyInstaller (6.15+) and Pydantic builds
- Used reqwest blocking client for shutdown call in on_window_event since the event handler is synchronous context
- Implemented three-phase polling (startup 1s, connected 5s, reconnecting 2s) with 30-second startup timeout that sets error state

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Relaxed Python dependency version pins for Python 3.14 compatibility**
- **Found during:** Task 1 (pip install)
- **Issue:** PyInstaller 6.13.0 and Pydantic 2.11.1 (exact versions from plan) are incompatible with Python 3.14; pip could not find matching distributions
- **Fix:** Changed requirements.txt to use >= version pins, allowing pip to resolve compatible versions (PyInstaller 6.19.0, Pydantic 2.12.5)
- **Files modified:** backend/requirements.txt
- **Verification:** pip install succeeds, all tests pass
- **Committed in:** d541384

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary for dependency installation on current Python version. No scope creep.

## Issues Encountered
- Python 2.7 was the default `pip` on PATH (pyenv); used `python3 -m pip` and venv to isolate
- PEP 668 prevented system-wide pip install; created backend/.venv virtual environment

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Backend and sidecar infrastructure complete for Plan 03 (API key management with keyring)
- proxy_request command enables Vue to call any backend endpoint through Tauri
- Key validation endpoints ready for Settings page integration
- All 13 tests (5 backend + 8 frontend) passing

## Self-Check: PASSED

All 15 created/modified files verified present. Both task commits (d541384, 86ac473) verified in git log.

---
*Phase: 01-foundation-and-infrastructure*
*Completed: 2026-03-12*
