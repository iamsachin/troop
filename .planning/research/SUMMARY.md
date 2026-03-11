# Project Research Summary

**Project:** Troop
**Domain:** Multi-agent AI chat desktop application (Tauri + Vue 3 + Python + SQLite)
**Researched:** 2026-03-11
**Confidence:** MEDIUM

## Executive Summary

Troop is a desktop application that enables "group chat" with multiple AI personalities simultaneously, where each personality auto-selects whether to respond based on relevance to the user's message. This is a genuinely novel product in the consumer/prosumer AI tools space — no major competitor (TypingMind, Poe, ChatGPT Custom GPTs, Claude Projects) offers multi-personality group chat with relevance-based routing. The recommended architecture is a three-tier stack: Tauri 2 (Rust desktop shell) + Vue 3 frontend + Python FastAPI backend running as a managed sidecar process, communicating over local HTTP with SSE for streaming. This stack is the right choice because the AI/ML ecosystem is Python-centric (official OpenAI, Anthropic, and MCP SDKs all target Python first), Tauri provides native desktop integration with dramatically smaller bundles than Electron, and FastAPI with asyncio handles concurrent multi-personality streaming naturally.

The recommended build approach is to layer complexity deliberately: establish the three-tier IPC communication in Phase 1 before writing any AI code, prove the streaming pipeline with a single personality in Phase 3, then add multi-agent orchestration on top of a working foundation in Phase 4. The core differentiator — relevance-based routing — is HIGH complexity and must be a dedicated phase focus, not an afterthought. The secondary differentiator — MCP tool integration per personality — is also HIGH complexity and belongs in its own phase after the multi-agent chat is proven. Avoid LangChain, LangGraph, AutoGen, and CrewAI entirely; Troop's orchestration model (human-in-the-loop, UI-driven personality management) does not match any framework's paradigm, and direct SDK calls with custom orchestration are simpler and more debuggable.

The two highest-risk areas are both in Phase 1: Tauri-Python sidecar lifecycle management and Python packaging/distribution. Both must be validated on a clean machine (no Python installed) before writing application features. Failing to address these in Phase 1 means any feature built on top of a broken IPC layer will need to be touched again during a painful late-stage rewrite. The multi-agent orchestration phase has the most UX risk: relevance evaluation latency (must be under 3 seconds with 6 personalities), uncontrolled parallel LLM costs, and context window overflow in long group conversations are all problems that emerge specifically from the multi-personality model and have no direct analogues in single-agent chat apps.

## Key Findings

### Recommended Stack

The stack is well-defined and each layer has a clear, justified role. Tauri 2 (Rust) manages the desktop shell, window lifecycle, and sidecar process management — it is intentionally thin. Vue 3 with Pinia handles all UI rendering and reactive state. Python runs as a FastAPI/uvicorn server on a random localhost port, handling all AI orchestration, LLM API calls, MCP client connections, and SQLite persistence. Communication flows Vue -> Tauri IPC -> Rust HTTP proxy -> Python; streaming responses return via Python SSE -> Rust Tauri events -> Vue reactive updates.

Critically: do not use LangChain, LangGraph, AutoGen, or CrewAI. These frameworks assume autonomous agent workflows; Troop's model is human-in-the-loop multi-personality chat, a different paradigm. Direct `openai` and `anthropic` Python SDKs with a custom orchestrator are simpler, more debuggable, and avoid a 50+ transitive dependency tree. Version compatibility is a concern: Tauri 2.x must match @tauri-apps/api 2.x, FastAPI 0.100+ requires Pydantic v2, and Tailwind 4.x has a different setup (CSS-first, @tailwindcss/vite) from v3.

**Core technologies:**
- Tauri 2 (Rust): desktop shell, sidecar lifecycle, IPC bridge — smallest viable desktop container, native OS APIs, Tauri 2 is stable
- Vue 3 + Pinia + Vue Router: frontend UI and state management — Composition API is mature, TypeScript support is excellent, reactivity maps cleanly to real-time streaming chat
- Python 3.11+ + FastAPI + uvicorn: AI backend — only option with first-class support from all three key SDKs (openai, anthropic, mcp)
- SQLite (via aiosqlite): local data persistence — zero-config, file-based, perfect for local-first desktop; WAL mode is mandatory from day one
- openai + anthropic SDKs: direct LLM access without framework abstraction overhead
- mcp (official Python SDK): MCP client/server integration — do not implement this protocol manually
- SSE (Server-Sent Events): streaming transport from Python to Vue — simpler than WebSockets for server-to-client one-way streaming

### Expected Features

The multi-personality group chat with relevance-based routing is Troop's sole core differentiator. Everything else is table stakes or tooling. The MVP must include a working relevance routing implementation (even a basic one) to test the core hypothesis.

**Must have (table stakes):**
- Personality CRUD with system prompts and model selection — the foundational building block for everything
- Group chat with streaming responses from multiple personalities — the core experience
- Relevance-based auto-routing — core differentiator, must ship to validate product hypothesis
- @mention targeting — escape hatch when auto-routing misses; overrides relevance checks
- Conversation history persistence in SQLite — users must not lose conversations
- API key management (OpenAI + Anthropic) — BYO keys is a key differentiator vs. subscription competitors
- Markdown rendering with code syntax highlighting and copy button — baseline AI chat UX expectation
- Error handling per personality — one failed API call must not break the whole chat
- Dark mode — low effort, high perceived quality impact
- Toggle personalities on/off mid-conversation — basic control

**Should have (competitive after MVP validation):**
- MCP tool integration per personality — adds true specialization beyond system prompts; complex but high value
- Knowledge attachment (file/link injection per personality) — deeper specialization, enhances relevance quality
- Per-personality token/message budgets — cost control and verbosity management
- Personality activity dashboard (live status, token usage, tool calls) — transparency into what personalities are doing
- Export conversations — users want to archive/share
- Message editing and response regeneration — expected from power users
- Conversation search — as conversation volume grows

**Defer to v2+:**
- Conversation branching/forking — complex tree-structured storage; defer until conversation patterns are understood
- RAG-based knowledge retrieval — defer until knowledge sets exceed context windows; full-text injection is sufficient for v1
- Cloud sync / account system — months of scope increase; local export/import is the right v1 answer
- Additional AI providers (Gemini, Ollama local models) — architecture supports it cleanly, defer until validated
- Personality templates/starter library — nice onboarding, but early adopters will build their own

**Explicit anti-features (do not build):**
- Inter-personality autonomous conversation (agent-to-agent) — runaway costs, incoherent output, wrong paradigm
- Personality marketplace — quality control and security nightmare
- Plugin/extension system — MCP is already the extension mechanism; don't duplicate it

### Architecture Approach

The architecture separates cleanly into three tiers with well-defined boundaries. The Rust/Tauri layer is intentionally thin: it does exactly three things — manages the Python sidecar process lifecycle, proxies IPC between frontend and backend, and provides native OS access (file system, dialogs, keychain). All business logic lives in Python. The Python backend is structured into five sub-layers: API (FastAPI endpoints), core (orchestration and relevance engine), agents (personality runtime and prompt assembly), providers (LLM abstraction over OpenAI/Anthropic), mcp (tool client management), and storage (SQLite repositories). The Vue frontend uses Pinia stores as the reactive state layer, with composables wrapping Tauri invoke calls and SSE event listeners.

**Major components:**
1. Tauri Shell (Rust) — sidecar lifecycle, IPC proxy, native OS access; stays thin
2. Vue 3 Frontend — chat UI, personality management UI, project management, real-time streaming display
3. Python Orchestrator (core/orchestrator.py) — the most critical file; handles message -> relevance check -> response generation pipeline
4. LLM Provider Abstraction (providers/) — normalizes OpenAI and Anthropic API differences behind a common interface
5. MCP Client Manager (mcp/) — per-personality MCP server lifecycle and tool dispatch
6. SQLite Storage (storage/) — repositories for projects, personalities, conversations, messages, settings

### Critical Pitfalls

1. **Tauri-Python sidecar lifecycle management** — Python startup takes 1-3 seconds; without a health check endpoint and process supervisor in Rust, the frontend will race against a not-yet-ready backend. Must be addressed in Phase 1. Validate by running the packaged app on a machine without Python installed.

2. **Python packaging/distribution** — PyInstaller bundling with any compiled extension (numpy, etc.) causes platform-specific failures. Validate Phase 1 packaging on a clean machine before writing application features. Keep Python dependencies minimal.

3. **Relevance evaluation latency** — With 6 active personalities, N sequential LLM relevance checks add 3-12 seconds before any response appears. Use keyword/embedding-based fast pass (<50ms) for clear cases; only call LLM for borderline cases. Set a hard latency budget: relevance must complete within 2 seconds total.

4. **Uncontrolled parallel LLM costs** — Naive multi-personality implementation fires N parallel API calls per message. Must design the orchestration pipeline (relevance -> ranked response -> ordered delivery) from the start, with a concurrency limiter (max 2-3 simultaneous LLM calls).

5. **SQLite write contention during streaming** — Multiple personalities streaming simultaneously create concurrent writes. Enable WAL mode from day one. Buffer streaming tokens in memory and flush to SQLite only when a response completes, not per-token.

6. **Context window overflow in group conversations** — 5 personalities responding per turn means 10-turn conversations have 50+ messages. Must implement a context window strategy (sliding window for MVP, summarization for v2) from the start, not as an afterthought. The data model must support summary message types.

7. **API key storage security** — Never store API keys as plain text in SQLite. Use the OS keychain via `tauri-plugin-stronghold` from day one.

## Implications for Roadmap

The architecture research directly prescribes a 6-phase build order. The phase structure below follows those dependencies exactly.

### Phase 1: Foundation and Infrastructure

**Rationale:** Every subsequent phase depends on the three-tier IPC communication (Vue -> Rust -> Python) working correctly. Getting this wrong means touching every feature later. Python packaging must also be validated here — a feature that can't ship is a feature that doesn't exist.
**Delivers:** Working three-tier app skeleton — Tauri launches Python sidecar, Vue can send a command and get a response, app starts and quits cleanly on a machine without Python installed.
**Addresses:** API key management (settings infrastructure), SQLite schema (initial tables), dark mode (CSS variables in app shell)
**Avoids:** Tauri-Python IPC Bottleneck (Pitfall 1), Python packaging failure (Pitfall 6), API key security (Pitfall 7), SQLite WAL mode (Pitfall 3 foundation)
**Key deliverables:** Health check endpoint, sidecar startup with port discovery, graceful shutdown protocol, PyInstaller bundle validated on clean machine, SQLite with WAL mode, CI building for target platforms

### Phase 2: Personality System (No AI Yet)

**Rationale:** AI responses need personalities to exist. This phase builds all personality and project management without any LLM calls, so the data model is solid before AI complexity enters.
**Delivers:** Full personality CRUD (create, edit, delete, list), project creation with personality assignment, personality library shared across projects — all persisted in SQLite, all visible in Vue UI.
**Addresses:** Personality CRUD (P1 feature), project management, personality library
**Avoids:** Conversation branching conflict (data model must be tree-capable if branching is desired; decide now)
**Key deliverables:** Personality editor, personality cards, project selector, Pinia stores wired to backend, SQLite repositories for personalities and projects

### Phase 3: Single-Agent Streaming Chat

**Rationale:** Multi-agent orchestration must build on a proven single-agent streaming pipeline. Prove the SSE pipeline end-to-end (Python -> Rust -> Vue) with one personality before multiplying complexity.
**Delivers:** Working chat with a single personality responding — streaming tokens appear in real-time, conversation persists in SQLite, settings page for API keys.
**Addresses:** Streaming responses (P1), conversation history/persistence (P1), markdown rendering (P1), error handling (P1)
**Avoids:** Synchronous LLM calls anti-pattern, direct frontend-to-Python communication anti-pattern, per-token SQLite writes (Pitfall 3)
**Key deliverables:** LLM provider abstraction (OpenAI first), SSE pipeline, streaming message component, message persistence on completion (not per-token), API key settings page with validation

### Phase 4: Multi-Agent Orchestration

**Rationale:** This is the core differentiator and the highest-complexity phase. It must have its own dedicated phase — bolting it onto single-agent chat creates the cost explosion and latency pitfalls. Anthropic provider added here so multi-model is proven before MCP adds more complexity.
**Delivers:** Group chat with multiple personalities responding based on relevance, @mention override, toggle personalities on/off, per-personality error isolation, personality detail panel with live stats.
**Addresses:** Relevance-based routing (core differentiator, P1), @mention targeting (P1), toggle personalities (P1), token budget tracking, personality activity dashboard (P2)
**Avoids:** Uncontrolled parallel LLM costs (Pitfall 2), relevance evaluation latency (Pitfall 4), context window overflow (Pitfall 7), SQLite write contention under streaming (Pitfall 3)
**Key deliverables:** Orchestrator with parallel relevance evaluation + sequential response delivery, fast relevance pass (keyword/embedding, not LLM for all cases), concurrency limiter (max 2-3 simultaneous LLM calls), Anthropic provider, context window sliding window, response ordering by relevance score

### Phase 5: Knowledge and MCP Integration

**Rationale:** Knowledge attachment and MCP tool integration enhance personalities that are already working. MCP requires its own dedicated phase because process lifecycle management for N MCP servers across M personalities is a distinct distributed systems problem.
**Delivers:** Per-personality knowledge attachment (file/link injection), MCP tool configuration per personality, graceful MCP failure handling.
**Addresses:** Knowledge attachment (P2), MCP tool integration (P2)
**Avoids:** MCP server lifecycle nightmare (Pitfall 5) — process registry, lazy loading, max 4 concurrent processes, graceful degradation when MCP fails
**Key deliverables:** File parsing and context injection pipeline, MCP client manager with process registry, per-personality MCP server config UI, tool result rendering in chat, timeout and circuit breaker for MCP calls

### Phase 6: Polish and Distribution

**Rationale:** Polish requires a working system to polish. Packaging and distribution concerns are validated here beyond the initial Phase 1 spike — final production bundling with all dependencies.
**Delivers:** Production-ready app — retry logic, graceful degradation, OS keychain for API keys, conversation export, message editing/regeneration, conversation search, final app packaging.
**Addresses:** Export conversations (P2), message editing/regeneration (P2), conversation search (P2), robust error handling
**Avoids:** Fat Rust layer anti-pattern, storing API keys unencrypted (switch to stronghold if not done in Phase 1)
**Key deliverables:** Per-personality retry with exponential backoff, conversation export (markdown/text), OS keychain integration, app packaging for macOS/Windows/Linux, conversation search (SQLite FTS5)

### Phase Ordering Rationale

- Phase 1 before everything: the IPC layer is load-bearing. No feature can be built until Vue-to-Python communication works and packaging is validated.
- Phase 2 before Phase 3: AI responses need personalities to attach to. Building the data model first means the SQLite schema doesn't need a painful migration when AI is added.
- Phase 3 before Phase 4: Multi-agent orchestration is built on top of a working single-agent streaming pipeline. Trying to build both simultaneously doubles debugging surface area.
- Phase 4 before Phase 5: MCP tools enhance personalities that already respond via multi-agent routing. Putting MCP in Phase 4 would mean debugging tool calls alongside orchestration bugs simultaneously.
- Phase 6 last: polish requires a working system. Export, search, and retry logic are meaningless until there's a complete conversation to export and search.

### Research Flags

Phases likely needing deeper research during planning:

- **Phase 1 (Foundation):** Tauri 2 sidecar API specifics, PyInstaller bundling with current dependency set — verify against current Tauri 2 documentation, the sidecar + Python packaging combination has known rough edges
- **Phase 4 (Multi-Agent Orchestration):** Relevance evaluation implementation strategy — keyword vs. embedding vs. single orchestrator LLM call; needs a spike/prototype to measure latency before committing to an approach
- **Phase 5 (MCP Integration):** MCP SDK current state — the protocol is relatively new and the official Python SDK is actively evolving; verify current SDK API and lifecycle management patterns before building

Phases with standard patterns (skip research-phase):

- **Phase 2 (Personality System):** Standard CRUD with SQLite and Vue forms — well-documented patterns, no novel challenges
- **Phase 3 (Single-Agent Streaming Chat):** FastAPI SSE + Tauri events is a documented pattern; OpenAI streaming SDK is well-documented
- **Phase 6 (Polish):** SQLite FTS5, exponential backoff, OS keychain via Tauri stronghold — all have established patterns

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | Library choices are well-justified; version numbers from training data (cutoff early 2025) — verify before installing. Tauri 2 + Python sidecar combination has less community documentation than Electron equivalents. |
| Features | MEDIUM | Competitive analysis based on training data through May 2025 — landscape may have shifted. Core differentiator (multi-personality group chat with relevance routing) appears genuinely unoccupied as of research date. |
| Architecture | MEDIUM | Three-tier architecture pattern is well-established. Multi-agent orchestration specifics (relevance implementation, parallel streaming display) are less documented and will need prototyping. |
| Pitfalls | MEDIUM-HIGH | Most pitfalls are well-established patterns (SQLite WAL, async Python, streaming UX). MCP-specific pitfalls have less community validation due to protocol's recency. |

**Overall confidence:** MEDIUM

### Gaps to Address

- **Relevance evaluation latency in practice:** Research recommends keyword/embedding fast pass, but the exact approach (local embeddings vs. cheap model call vs. single orchestrator prompt) needs a latency spike in Phase 4 before committing to an implementation. The 2-second budget is a target, not a guarantee.
- **PyInstaller + async Python + aiosqlite bundling behavior:** Known to be finicky. Phase 1 must produce a working packaged binary on a clean machine as a gate before any feature work begins.
- **MCP SDK stability:** The official `mcp` Python SDK is relatively new. Verify current API surface and lifecycle management capabilities before Phase 5 planning.
- **Tauri 2 version specifics:** All Tauri 2 plugin names and APIs should be verified against current documentation — the plugin system changed significantly between Tauri 1.x and 2.x, and the research is based on training data.
- **Conversation branching decision:** If branching is desired before v2, the SQLite schema must be tree-structured from the start (Phase 2). The linear-to-tree migration is painful. This must be decided before Phase 2 begins, not after.

## Sources

### Primary (HIGH confidence)
- Vue 3 documentation (vuejs.org) — Composition API, Pinia, Vue Router patterns
- FastAPI documentation (fastapi.tiangolo.com) — async patterns, SSE, streaming responses
- OpenAI Python SDK (github.com/openai/openai-python) — streaming, function calling, async client
- Anthropic Python SDK (github.com/anthropics/anthropic-sdk-python) — streaming, tool use, system prompts
- SQLite WAL mode documentation — concurrent access patterns, write-ahead logging
- OpenAI and Anthropic API rate limit and streaming documentation

### Secondary (MEDIUM confidence)
- Tauri v2 documentation (tauri.app/v2/) — sidecar pattern, plugin system, IPC bridge
- MCP specification (modelcontextprotocol.io) — protocol design, Python SDK lifecycle
- Multi-agent orchestration patterns from LangChain, AutoGen, CrewAI community experience
- Tauri + Python bundling discussions from Tauri GitHub issues and Discord

### Tertiary (LOW confidence)
- Competitive analysis of TypingMind, Poe, ChatGPT Custom GPTs, Claude Projects — based on training data through May 2025; verify current feature sets before finalizing competitive positioning
- PyInstaller + Python 3.11 async bundling behavior — community reports, needs direct validation

---
*Research completed: 2026-03-11*
*Ready for roadmap: yes*
