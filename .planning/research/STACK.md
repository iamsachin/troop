# Stack Research

**Domain:** Multi-agent AI chat desktop application (Tauri + Vue 3 + Python)
**Researched:** 2026-03-11
**Confidence:** MEDIUM (web search/fetch unavailable; versions based on training data through early 2025 -- verify before installing)

> **VERSION DISCLAIMER:** All version numbers below are from training data (cutoff ~early 2025). Run `pip install --upgrade <package>` and `npm install <package>@latest` to get current versions. The architectural choices and library selections remain valid regardless of minor version bumps.

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended | Confidence |
|------------|---------|---------|-----------------|------------|
| Tauri | 2.x (2.1+) | Desktop app shell | Rust-based, ~10x smaller bundles than Electron, native OS integration, sidecar support for Python process management. Tauri 2 is stable with mobile support and improved plugin system. | HIGH |
| Vue 3 | 3.5+ | Frontend UI framework | Composition API is mature, excellent TypeScript support, lighter than React for desktop apps. Vue's reactivity system maps well to real-time chat UIs. | HIGH |
| Python | 3.11+ | Backend: AI orchestration, storage, MCP | Best AI/ML ecosystem (LangChain, OpenAI SDK, Anthropic SDK, MCP SDK all Python-first). Runs as Tauri sidecar process. | HIGH |
| SQLite | 3.x (via aiosqlite) | Local data storage | Zero-config, file-based, perfect for local-first desktop apps. No separate database process needed. | HIGH |

### Frontend Stack

| Library | Version | Purpose | Why Recommended | Confidence |
|---------|---------|---------|-----------------|------------|
| Vite | 6.x | Build tool / dev server | Default for Vue 3 projects, HMR is instant, Tauri integrates natively with Vite. | HIGH |
| TypeScript | 5.x | Type safety | Non-negotiable for a project this complex. Catches IPC contract mismatches at compile time. | HIGH |
| Pinia | 2.x | State management | Official Vue store, replaces Vuex. Simpler API, full TypeScript support, devtools integration. | HIGH |
| Vue Router | 4.x | Client-side routing | Navigate between settings, projects, chat views. Official and stable. | HIGH |
| @tauri-apps/api | 2.x | Tauri IPC bridge | Call Rust commands, manage sidecar, access filesystem. Must match Tauri core version. | HIGH |
| Tailwind CSS | 4.x | Utility-first CSS | Rapid UI development, great for chat-style layouts. v4 uses CSS-first configuration. | MEDIUM |
| Markdown-it | 14.x | Markdown rendering | AI responses contain markdown. Lightweight, extensible, supports syntax highlighting plugins. | HIGH |
| Highlight.js | 11.x | Code syntax highlighting | AI responses frequently contain code blocks. Pairs with markdown-it. | HIGH |

### Python Backend Stack

| Library | Version | Purpose | Why Recommended | Confidence |
|---------|---------|---------|-----------------|------------|
| FastAPI | 0.115+ | HTTP API server | Async-native, automatic OpenAPI docs, Pydantic validation. The Python backend exposes endpoints that Tauri's Rust layer calls. | HIGH |
| Uvicorn | 0.34+ | ASGI server | Production-grade async server for FastAPI. Runs inside the sidecar process. | HIGH |
| openai | 1.x | OpenAI API client | Official SDK. Supports streaming, function calling, assistants API. Async support built in. | HIGH |
| anthropic | 0.39+ | Anthropic API client | Official SDK. Supports streaming, tool use, system prompts. Async support built in. | HIGH |
| mcp | 1.x | MCP client/server SDK | Official Anthropic MCP Python SDK. Handles tool discovery, context injection, server lifecycle. This is the standard way to integrate MCP. | MEDIUM |
| aiosqlite | 0.20+ | Async SQLite driver | Non-blocking SQLite access for the async backend. Wraps sqlite3 with asyncio. | HIGH |
| Pydantic | 2.x | Data validation/models | Shared model definitions for API contracts, personality configs, conversation schemas. FastAPI requires it. | HIGH |
| python-dotenv | 1.x | Environment config | Load API keys from .env files. Simple, standard. | HIGH |
| httpx | 0.27+ | HTTP client | For MCP server communication and any outbound HTTP. Async-native, replaces requests. | HIGH |

### Tauri / Rust Layer

| Component | Purpose | Why Recommended | Confidence |
|-----------|---------|-----------------|------------|
| tauri-plugin-shell | Sidecar management | Spawns and manages the Python backend process. Handles lifecycle (start/stop/restart). | HIGH |
| tauri-plugin-store | Persistent key-value store | Store app preferences, window state, API key references (encrypted). Built-in Tauri plugin. | HIGH |
| tauri-plugin-dialog | Native dialogs | File pickers for knowledge ingestion, confirmation dialogs. | MEDIUM |
| tauri-plugin-fs | Filesystem access | Read/write personality knowledge files, export conversations. | MEDIUM |
| Serde | Rust serialization | IPC message serialization between frontend and Rust, Rust and Python. Standard in Tauri. | HIGH |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| @tauri-apps/cli | Tauri dev/build commands | `npm run tauri dev` for development, `npm run tauri build` for production |
| Vitest | Frontend unit testing | Vue Test Utils compatible, Vite-native, fast |
| Playwright | E2E testing | Can test Tauri apps via webdriver protocol |
| pytest + pytest-asyncio | Backend testing | Standard Python testing with async support |
| Ruff | Python linting/formatting | Replaces flake8 + black + isort. 10-100x faster. Single tool. |
| ESLint + Prettier | Frontend linting/formatting | Standard Vue/TypeScript tooling |
| Vue DevTools | Frontend debugging | Browser extension for inspecting Vue component state and Pinia stores |

## Architecture: How the Layers Connect

```
[Vue 3 Frontend] <--IPC--> [Tauri Rust Core] <--HTTP/Sidecar--> [Python Backend]
                                    |                                    |
                              Native OS APIs                      AI Provider APIs
                              Plugin System                       MCP Servers
                              Window Management                   SQLite Database
```

**Communication pattern:** The Vue frontend communicates with the Rust layer via Tauri's IPC (`invoke`). The Rust layer manages the Python sidecar process and can proxy requests to it. The Python backend runs a FastAPI server on a local port (e.g., `127.0.0.1:11435`) that both the Rust layer and potentially the frontend can call directly.

**Why FastAPI over direct stdin/stdout IPC:** A local HTTP server is more debuggable, supports concurrent requests naturally, enables SSE for streaming AI responses, and allows the frontend to call Python directly for real-time updates without routing through Rust.

## Installation

```bash
# Prerequisites
# - Node.js 20+ (LTS)
# - Python 3.11+
# - Rust (via rustup)
# - Tauri prerequisites: https://v2.tauri.app/start/prerequisites/

# Scaffold Tauri + Vue project
npm create tauri-app@latest troop -- --template vue-ts
cd troop

# Frontend dependencies
npm install pinia vue-router@4
npm install tailwindcss @tailwindcss/vite
npm install markdown-it highlight.js
npm install -D @types/markdown-it

# Tauri plugins (from project root)
npm run tauri add shell
npm run tauri add store
npm run tauri add dialog
npm run tauri add fs

# Python backend (in a subdirectory, e.g., backend/)
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv/Scripts/activate on Windows

pip install fastapi uvicorn[standard]
pip install openai anthropic
pip install mcp
pip install aiosqlite
pip install httpx
pip install python-dotenv
pip install pydantic

# Dev dependencies
pip install pytest pytest-asyncio
pip install ruff
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Tauri 2 | Electron | If you need mature ecosystem of plugins, broader community support, or WebView compatibility isn't an issue. Electron is 5-10x larger bundle but more battle-tested. |
| FastAPI (HTTP sidecar) | Direct stdin/stdout IPC | If you want zero network overhead and simpler architecture. Works for small apps but becomes painful with streaming responses and concurrent personality requests. |
| Pinia | Vuex 4 | Never. Pinia is the official successor. Vuex 4 is maintenance mode. |
| Tailwind CSS 4 | UnoCSS | If you want faster builds and more flexible preset system. UnoCSS is compatible and lighter but smaller community. |
| aiosqlite | SQLAlchemy async | If you need ORM features, migrations, and complex queries. Heavier but better for complex data models. Consider SQLAlchemy if personality/conversation schema gets complex. |
| Ruff | Black + flake8 + isort | Never. Ruff replaces all three, is written in Rust, and is 10-100x faster. |
| markdown-it | marked | If you want simpler API. markdown-it has better plugin ecosystem for custom rendering (personality avatars in messages, etc). |
| httpx | aiohttp | If you need WebSocket client support. httpx is cleaner API for standard HTTP but aiohttp has more protocol support. |
| mcp (official SDK) | Custom MCP implementation | Never for v1. The official SDK handles protocol negotiation, capability discovery, and lifecycle. Rolling your own is a maintenance burden. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| Electron | 150MB+ bundles, high memory usage, overkill for this app | Tauri 2 |
| Vuex | Deprecated in favor of Pinia, worse TypeScript support | Pinia |
| LangChain | Massive dependency tree, heavy abstraction layer, overkill for direct API calls with known providers. Adds complexity without proportional value when you only need OpenAI + Anthropic. | Direct openai/anthropic SDKs + custom orchestration |
| LangGraph | Same concerns as LangChain. Multi-agent orchestration here is UI-driven (personalities), not graph-driven. | Custom personality orchestration logic |
| AutoGen / CrewAI | Designed for autonomous multi-agent workflows, not interactive chat with human-in-the-loop. Wrong paradigm for this app. | Custom orchestration with direct SDKs |
| Flask | Synchronous by default. AI streaming and concurrent personality responses require async. | FastAPI |
| requests | Synchronous HTTP client. Blocks the event loop. | httpx (async-native) |
| SQLAlchemy (as default) | Overkill for v1. Adds migration complexity. Start with raw aiosqlite, upgrade if schema gets complex. | aiosqlite with raw SQL |
| Vuetify / Element Plus | Heavy component libraries. For a chat app, custom components with Tailwind are lighter and more flexible. | Tailwind CSS + custom components |
| Python 3.9/3.10 | Missing `asyncio.TaskGroup`, `tomllib`, improved typing features that simplify async orchestration code. | Python 3.11+ |

## Stack Patterns by Variant

**If AI response streaming is critical (it is):**
- Use Server-Sent Events (SSE) from FastAPI to frontend
- FastAPI streams from OpenAI/Anthropic SDK's streaming responses
- Frontend uses `EventSource` or `fetch` with `ReadableStream` to consume
- Each personality response streams independently

**If MCP server count grows large:**
- Pool MCP client connections per personality
- Lazy-connect: only establish MCP connections when a personality is activated in a project
- Use `mcp` SDK's session management to handle lifecycle

**If offline/local model support is added later:**
- Add `ollama` Python client (Ollama exposes OpenAI-compatible API)
- The openai SDK can point to `localhost:11434` for local models
- Architecture supports this without changes -- just another provider URL

**If conversation history grows large:**
- Implement sliding window + summarization for context management
- SQLite handles millions of rows fine; the bottleneck is context window, not storage
- Consider SQLite FTS5 extension for searching conversation history

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Tauri 2.x | @tauri-apps/api 2.x | Must match major versions. Don't mix Tauri 1.x plugins with 2.x core. |
| Vue 3.5+ | Vue Router 4.x, Pinia 2.x | All part of the Vue 3 ecosystem. Versions are coordinated. |
| FastAPI 0.100+ | Pydantic 2.x | FastAPI migrated to Pydantic v2. Do not use Pydantic v1. |
| openai 1.x | httpx 0.25+ | OpenAI SDK uses httpx internally. Version conflicts possible if pinning httpx too tightly. |
| mcp 1.x | Python 3.10+ | MCP SDK requires modern Python. Verify minimum Python version in their docs. |
| Tailwind 4.x | Vite 6.x | Tailwind v4 uses @tailwindcss/vite plugin instead of PostCSS. Different setup from v3. |

## Key Architectural Decisions in Stack

### 1. Python as Sidecar, Not Embedded
Tauri manages a Python process as a sidecar (bundled executable). The Python backend is compiled with PyInstaller or similar for distribution. This keeps the Rust layer thin (just IPC routing and OS integration) and the Python layer handles all business logic.

### 2. No LangChain -- Custom Orchestration
The personality orchestration (relevance detection, turn-taking, limit enforcement) is specific to Troop's UX model. LangChain's abstractions don't map to "multiple personalities evaluating relevance before responding." Direct SDK calls with a custom orchestrator class are simpler, more debuggable, and avoid a 50+ transitive dependency tree.

### 3. SSE for Streaming, REST for Commands
- **SSE (Server-Sent Events):** AI response streaming, personality status updates, real-time activity
- **REST:** CRUD operations (personalities, projects, conversations), settings, one-shot commands
- **Why not WebSockets:** SSE is simpler for server-to-client streaming (which is the primary pattern here). WebSockets add bidirectional complexity we don't need.

### 4. SQLite with Raw SQL, Not ORM
For v1, the schema is straightforward (projects, personalities, conversations, messages, settings). Raw SQL with aiosqlite is faster to develop, has zero abstraction overhead, and avoids migration tooling complexity. If schema complexity grows, migrate to SQLAlchemy + Alembic.

## Sources

- Tauri v2 documentation (tauri.app/v2/) -- sidecar pattern, plugin system [training data, MEDIUM confidence]
- Vue 3 documentation (vuejs.org) -- Composition API, ecosystem [training data, HIGH confidence]
- FastAPI documentation (fastapi.tiangolo.com) -- async patterns, SSE [training data, HIGH confidence]
- OpenAI Python SDK (github.com/openai/openai-python) -- streaming, function calling [training data, HIGH confidence]
- Anthropic Python SDK (github.com/anthropics/anthropic-sdk-python) -- streaming, tool use [training data, HIGH confidence]
- MCP specification (modelcontextprotocol.io) -- protocol design, Python SDK [training data, MEDIUM confidence]
- Pinia documentation (pinia.vuejs.org) -- state management [training data, HIGH confidence]

> **NOTE:** All version numbers should be verified against current releases before installing. The library choices and architectural patterns are stable recommendations, but specific version numbers may have advanced since training data cutoff.

---
*Stack research for: Multi-agent AI chat desktop app (Troop)*
*Researched: 2026-03-11*
