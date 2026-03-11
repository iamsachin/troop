# Architecture Research

**Domain:** Multi-agent AI chat desktop application (Tauri + Vue 3 + Python + SQLite)
**Researched:** 2026-03-11
**Confidence:** MEDIUM (based on training data; web verification unavailable)

## Standard Architecture

### System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     Tauri Desktop Shell (Rust)                    │
│  ┌────────────────────────────┐  ┌─────────────────────────────┐ │
│  │    Vue 3 Frontend (WebView) │  │  Rust Core (Tauri Commands) │ │
│  │                            │  │                             │ │
│  │  ┌──────┐ ┌──────┐ ┌────┐ │  │  - Sidecar lifecycle mgmt   │ │
│  │  │Views │ │Stores│ │Comp│ │  │  - IPC bridge to frontend   │ │
│  │  │      │ │(Pinia│ │onen│ │  │  - HTTP proxy to Python     │ │
│  │  │      │ │)     │ │ts  │ │  │  - File system access       │ │
│  │  └──┬───┘ └──┬───┘ └──┬─┘ │  │  - Window management        │ │
│  │     │        │        │   │  │                             │ │
│  └─────┴────────┴────────┴───┘  └──────────────┬──────────────┘ │
│              Tauri IPC (invoke/events)          │                │
└─────────────────────────────────────────────────┼────────────────┘
                                                  │
                              HTTP (localhost) or Sidecar stdio
                                                  │
┌─────────────────────────────────────────────────┼────────────────┐
│                     Python Backend                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐    │
│  │  API Layer   │  │  AI Engine   │  │  Storage Layer       │    │
│  │  (FastAPI)   │  │              │  │                      │    │
│  │  - REST      │  │  - Orchestr. │  │  - SQLite via        │    │
│  │  - WebSocket │  │  - Relevance │  │    SQLAlchemy/       │    │
│  │  - SSE       │  │  - MCP Client│  │    aiosqlite         │    │
│  │              │  │  - Streaming │  │  - File/knowledge    │    │
│  └──────┬───────┘  └──────┬──────┘  └──────────┬───────────┘    │
│         │                 │                     │                │
│  ┌──────┴─────────────────┴─────────────────────┴───────────┐    │
│  │              Personality Management Core                   │    │
│  │  - System prompt assembly                                 │    │
│  │  - Token/message limit tracking                           │    │
│  │  - Context window management                              │    │
│  │  - Knowledge injection                                    │    │
│  └───────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Tauri Shell (Rust) | App lifecycle, window management, sidecar process management, IPC bridge, native OS access | Tauri v2 with `tauri-plugin-shell` for sidecar |
| Vue 3 Frontend | UI rendering, user interaction, local UI state, real-time message display | Vue 3 + Pinia + Vue Router |
| Python API Layer | HTTP/WebSocket server exposing backend functionality to frontend | FastAPI with uvicorn |
| AI Engine | LLM API calls, streaming, relevance evaluation, multi-agent orchestration | asyncio-based orchestrator calling OpenAI/Anthropic SDKs |
| Personality Manager | System prompt assembly, knowledge injection, limit tracking, MCP tool binding | Python service classes |
| Storage Layer | CRUD for projects, personalities, conversations, messages | SQLite via aiosqlite or SQLAlchemy async |
| MCP Client | Connecting to MCP servers per personality for tools and context | Python MCP SDK client |

## Communication Architecture: The Critical Decision

The most important architectural decision for Troop is **how the Vue 3 frontend talks to the Python backend through the Tauri shell**. There are two viable patterns:

### Option A: Python as HTTP Server (Recommended)

```
Vue 3  --[Tauri invoke]--> Rust  --[HTTP/WS]--> Python (FastAPI on localhost)
Vue 3  <--[Tauri events]-- Rust  <--[HTTP/WS]-- Python
```

**How it works:**
1. Tauri launches Python as a sidecar process on app start
2. Python runs FastAPI on a random localhost port
3. Rust reads the port from Python's stdout and stores it
4. Frontend calls Tauri commands which proxy to Python's HTTP API
5. For streaming AI responses, use WebSocket or Server-Sent Events (SSE)

**Why this is recommended for Troop:**
- FastAPI is mature, async-native, and built for this exact pattern
- WebSocket support is critical for streaming multi-agent responses
- SSE works well for one-way streaming (AI responses flowing to frontend)
- Easy to develop and test Python backend independently (just run FastAPI)
- Clean separation: frontend never directly touches Python, Rust mediates

### Option B: Python via Sidecar stdio

```
Vue 3  --[Tauri invoke]--> Rust  --[stdin JSON]--> Python process
Vue 3  <--[Tauri events]-- Rust  <--[stdout JSON]-- Python process
```

**Why NOT recommended for Troop:**
- stdio is line-buffered and awkward for streaming AI responses
- No built-in concept of concurrent requests (must implement multiplexing)
- Harder to debug (no curl/Postman testing)
- MCP servers themselves use stdio; nesting stdio protocols gets messy

### Chosen Pattern: HTTP Server with Tauri Proxy

The Rust layer acts as a thin proxy. This keeps the frontend clean (it only knows Tauri commands) while giving the Python backend full HTTP server capabilities.

## Recommended Project Structure

```
troop/
├── src-tauri/                    # Rust / Tauri shell
│   ├── src/
│   │   ├── main.rs              # App entry, sidecar launch
│   │   ├── commands/            # Tauri command handlers
│   │   │   ├── mod.rs
│   │   │   ├── proxy.rs         # HTTP proxy to Python
│   │   │   └── system.rs        # App lifecycle commands
│   │   └── sidecar.rs           # Python process management
│   ├── Cargo.toml
│   └── tauri.conf.json
│
├── src/                          # Vue 3 frontend
│   ├── App.vue
│   ├── main.ts
│   ├── router/
│   │   └── index.ts
│   ├── stores/                   # Pinia stores
│   │   ├── chat.ts              # Active conversation state
│   │   ├── personalities.ts     # Personality library state
│   │   ├── projects.ts          # Project list state
│   │   └── settings.ts          # API keys, preferences
│   ├── composables/             # Vue composables
│   │   ├── useChat.ts           # Chat interaction logic
│   │   ├── useStream.ts         # SSE/WebSocket streaming
│   │   └── usePersonality.ts    # Personality CRUD
│   ├── components/
│   │   ├── chat/
│   │   │   ├── ChatPanel.vue        # Main chat area
│   │   │   ├── MessageBubble.vue    # Single message display
│   │   │   ├── MessageInput.vue     # User input area
│   │   │   └── StreamingMessage.vue # In-progress AI response
│   │   ├── personality/
│   │   │   ├── PersonalityCard.vue      # Card in sidebar
│   │   │   ├── PersonalityEditor.vue    # Create/edit form
│   │   │   ├── PersonalityDetail.vue    # Bottom-left detail panel
│   │   │   └── PersonalityList.vue      # Sidebar list
│   │   ├── project/
│   │   │   ├── ProjectSelector.vue
│   │   │   └── ProjectSettings.vue
│   │   └── layout/
│   │       ├── AppShell.vue         # Main layout wrapper
│   │       ├── Sidebar.vue          # Left panel
│   │       └── DetailPanel.vue      # Bottom-left panel
│   ├── views/
│   │   ├── ChatView.vue             # Main chat page
│   │   ├── SettingsView.vue         # API keys, app config
│   │   └── PersonalityLibrary.vue   # Global personality mgmt
│   ├── services/
│   │   └── api.ts                   # Tauri invoke wrappers
│   └── types/
│       └── index.ts                 # TypeScript interfaces
│
├── backend/                      # Python backend
│   ├── main.py                  # FastAPI app, uvicorn entry
│   ├── api/
│   │   ├── __init__.py
│   │   ├── chat.py              # Chat/conversation endpoints
│   │   ├── personalities.py     # Personality CRUD endpoints
│   │   ├── projects.py          # Project CRUD endpoints
│   │   └── settings.py          # Settings endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   ├── orchestrator.py      # Multi-agent orchestration
│   │   ├── relevance.py         # Relevance evaluation engine
│   │   ├── streaming.py         # SSE/streaming response mgmt
│   │   └── limiter.py           # Token/message limit tracker
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── personality.py       # Personality runtime (active agent)
│   │   ├── prompt_builder.py    # System prompt assembly
│   │   └── context.py           # Knowledge/context injection
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # Abstract LLM provider
│   │   ├── openai.py            # OpenAI API client
│   │   └── anthropic.py         # Anthropic API client
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── client.py            # MCP client manager
│   │   └── registry.py          # Per-personality MCP server registry
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py          # SQLite connection, migrations
│   │   ├── models.py            # SQLAlchemy/dataclass models
│   │   └── repositories.py     # Data access layer
│   └── requirements.txt
│
├── package.json                 # Frontend dependencies
├── vite.config.ts               # Vite config for Vue
└── tsconfig.json
```

### Structure Rationale

- **src-tauri/:** Thin Rust shell. Its only jobs are sidecar management and proxying. Minimal logic here.
- **src/:** Standard Vue 3 app structure. Pinia stores hold UI state. Services wrap Tauri invocations. Components split by domain (chat, personality, project).
- **backend/:** The real brain. Separated into API (endpoints), core (orchestration logic), agents (personality runtime), providers (LLM abstraction), mcp (tool integration), storage (SQLite).
- **backend/core/orchestrator.py:** The most critical file. Handles "user sends message -> determine which personalities respond -> collect and stream responses."

## Architectural Patterns

### Pattern 1: Sidecar Lifecycle Management

**What:** Tauri launches the Python backend as a sidecar process on app startup and monitors its health.
**When to use:** Always -- this is the bridge between Tauri and Python.
**Trade-offs:** Adds startup latency (Python init), but provides clean process isolation.

```rust
// src-tauri/src/sidecar.rs (conceptual)
use tauri::Manager;
use tauri_plugin_shell::ShellExt;

pub async fn start_python_backend(app: &tauri::AppHandle) -> Result<u16, String> {
    let sidecar = app.shell()
        .sidecar("troop-backend")
        .expect("failed to create sidecar");

    let (mut rx, child) = sidecar.spawn().expect("failed to spawn sidecar");

    // Python prints port number to stdout on startup
    // Read first line to get the port
    // Store child handle for cleanup on app exit
}
```

**Key details:**
- Python binary must be bundled (PyInstaller/PyOxidizer) or Python must be a dependency
- The sidecar prints its port to stdout so Rust knows where to connect
- Tauri v2 uses `tauri-plugin-shell` for sidecar support
- On app close, Rust must kill the Python process cleanly

### Pattern 2: Event-Driven Streaming for AI Responses

**What:** AI responses stream from Python to Vue via SSE (Server-Sent Events) through Tauri events.
**When to use:** Every time a personality generates a response.
**Trade-offs:** More complex than request/response, but essential for UX (users see tokens appearing).

```
User sends message
    │
    ▼
Vue calls Tauri command "send_message"
    │
    ▼
Rust forwards to Python POST /chat/message
    │
    ▼
Python orchestrator evaluates relevance for each active personality
    │
    ├── Personality A: relevant (score > threshold)
    ├── Personality B: not relevant (skip)
    └── Personality C: relevant (score > threshold)
    │
    ▼
Python opens SSE stream back to Rust
    │
    ▼
Rust emits Tauri events to frontend:
    - "personality-response-start" { personality_id, ... }
    - "personality-response-chunk" { personality_id, chunk, ... }
    - "personality-response-end"   { personality_id, full_text, ... }
    │
    ▼
Vue Pinia store appends chunks to active messages in real-time
```

**Implementation approach:**
- Python returns an SSE stream (FastAPI `StreamingResponse` with `text/event-stream`)
- Rust reads the SSE stream and re-emits as Tauri events
- Vue listens to Tauri events and updates Pinia store reactively
- Each event includes `personality_id` so frontend knows which message bubble to update

### Pattern 3: Parallel Personality Evaluation with Sequential Display

**What:** All personalities evaluate relevance concurrently, but responses display one at a time (or in controlled parallel) to avoid UI chaos.
**When to use:** Every group chat message from the user.
**Trade-offs:** Concurrent evaluation is fast, but concurrent streaming of 5+ personalities is unreadable.

```python
# backend/core/orchestrator.py (conceptual)
async def handle_message(message: str, project_id: str):
    active_personalities = await get_active_personalities(project_id)

    # Phase 1: Parallel relevance check (fast, lightweight)
    relevance_tasks = [
        evaluate_relevance(p, message) for p in active_personalities
    ]
    relevance_results = await asyncio.gather(*relevance_tasks)

    # Filter to relevant personalities, sort by relevance score
    responding = sorted(
        [(p, score) for p, score in zip(active_personalities, relevance_results)
         if score > RELEVANCE_THRESHOLD],
        key=lambda x: x[1], reverse=True
    )

    # Phase 2: Sequential (or controlled parallel) response generation
    for personality, score in responding:
        if personality.is_at_limit():
            continue
        async for chunk in generate_response(personality, message):
            yield format_sse(personality.id, chunk)
        personality.increment_usage()
```

### Pattern 4: LLM Provider Abstraction

**What:** A common interface over OpenAI and Anthropic APIs so personality config just specifies "provider" and "model."
**When to use:** All LLM calls.
**Trade-offs:** Slight abstraction cost, but essential for multi-provider support.

```python
# backend/providers/base.py
from abc import ABC, abstractmethod
from typing import AsyncIterator

class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, messages: list, model: str, **kwargs) -> str: ...

    @abstractmethod
    async def stream(self, messages: list, model: str, **kwargs) -> AsyncIterator[str]: ...

    @abstractmethod
    async def complete_with_tools(self, messages: list, model: str,
                                   tools: list, **kwargs) -> dict: ...
```

## Data Flow

### Message Flow (Primary)

```
User types message in ChatPanel
    │
    ▼
MessageInput.vue emits → useChat composable
    │
    ▼
useChat calls api.sendMessage() → Tauri invoke("send_message", { ... })
    │
    ▼
Rust command handler → HTTP POST to Python /api/chat/message
    │
    ▼
Python orchestrator:
    1. Save user message to SQLite
    2. Load active personalities for project
    3. Check @mentions (direct to specific personality)
    4. Evaluate relevance for each (parallel)
    5. For each relevant personality:
       a. Build full prompt (system + knowledge + conversation history)
       b. Check token/message limits
       c. Call LLM provider with streaming
       d. Yield SSE chunks tagged with personality_id
       e. Save completed response to SQLite
       f. Update usage counters
    │
    ▼
SSE stream flows: Python → Rust → Tauri events → Vue
    │
    ▼
Pinia chat store:
    - Creates placeholder message per personality
    - Appends chunks as they arrive
    - Marks message complete on "end" event
    - Updates personality detail panel (token count, status)
```

### State Management

```
┌─────────────────────────────────────────────────┐
│              Pinia Stores (Frontend)              │
│                                                  │
│  chatStore          personalityStore  projectStore│
│  - messages[]       - personalities[] - projects[]│
│  - activeStreams    - activeInProject  - current  │
│  - conversationId  - editingId                   │
│                                                  │
│  settingsStore                                    │
│  - apiKeys (encrypted at rest)                   │
│  - preferences                                   │
└──────────────────────┬───────────────────────────┘
                       │
              Tauri invoke / events
                       │
┌──────────────────────┴───────────────────────────┐
│              Python State                         │
│                                                  │
│  SQLite (persistent)     In-Memory (runtime)     │
│  - conversations         - active MCP connections│
│  - messages              - streaming state       │
│  - personalities         - usage counters        │
│  - projects              - relevance cache       │
│  - personality_projects                          │
└──────────────────────────────────────────────────┘
```

### Key Data Flows

1. **Personality CRUD:** Vue form -> Tauri invoke -> Python REST -> SQLite -> response -> Pinia store update
2. **AI Streaming:** Python SSE -> Rust event emission -> Vue event listener -> Pinia reactive update -> DOM re-render
3. **MCP Tool Call:** During AI response, personality requests tool -> Python MCP client calls MCP server -> result injected into conversation -> continue streaming
4. **Knowledge Injection:** On personality activation, Python loads attached files/links -> chunks into context -> prepends to system prompt or injects as user context messages

## SQLite Schema (Conceptual)

```sql
-- Core entities
projects (id, name, created_at, updated_at)
personalities (id, name, avatar, system_prompt, model_provider, model_name,
              max_tokens, max_messages, created_at, updated_at)
personality_projects (personality_id, project_id, is_active, sort_order)

-- Knowledge
knowledge_items (id, personality_id, type, content, source_url, embedded_at)

-- Conversations
conversations (id, project_id, title, created_at)
messages (id, conversation_id, personality_id, role, content,
         token_count, created_at)

-- MCP
mcp_servers (id, personality_id, name, command, args, env, purpose)

-- Settings
settings (key, value, encrypted)
```

## Scaling Considerations

| Concern | At MVP | At Heavy Use | Notes |
|---------|--------|--------------|-------|
| Concurrent LLM calls | 2-3 personalities per message | 8-10 personalities | asyncio handles this well; LLM API is the bottleneck, not local compute |
| SQLite writes | Single-user, no contention | Long conversations (10K+ messages) | WAL mode, periodic VACUUM, consider pagination |
| Context window | Short conversations | 100+ message threads | Must implement sliding window or summarization |
| MCP connections | 1-2 servers per personality | 5+ servers across personalities | Connection pooling, lazy initialization |
| Python memory | ~100MB baseline | Large knowledge bases loaded | Lazy loading, chunked processing |

### Scaling Priorities

1. **First bottleneck: Context window management.** Long conversations will exceed LLM context limits. Need sliding window + summarization before anything else scales.
2. **Second bottleneck: Concurrent streaming.** When 5+ personalities respond simultaneously, the UI must gracefully handle parallel streams without overwhelming the user or the event system.

## Anti-Patterns

### Anti-Pattern 1: Direct Frontend-to-Python Communication

**What people do:** Vue 3 makes HTTP calls directly to the Python FastAPI server, bypassing Tauri.
**Why it is wrong:** Tauri's security model requires all external communication to go through the Rust layer. Direct fetch() calls to localhost require allowlist configuration and lose Tauri's security sandbox. It also makes the Rust layer pointless.
**Do this instead:** All communication goes through Tauri invoke() commands. Rust proxies to Python. This maintains the security boundary and keeps a single communication pattern.

### Anti-Pattern 2: Synchronous LLM Calls

**What people do:** Use blocking requests to LLM APIs, waiting for full response before sending to frontend.
**Why it is wrong:** Users stare at a blank screen for 5-30 seconds per personality. With multiple personalities, total wait time is unacceptable.
**Do this instead:** Stream every LLM response. Use async generators in Python, SSE to Rust, Tauri events to Vue. Tokens appear as they arrive.

### Anti-Pattern 3: Fat Rust Layer

**What people do:** Put business logic, AI orchestration, or data manipulation in the Rust Tauri layer.
**Why it is wrong:** The Rust layer should be thin. AI/ML ecosystem is Python-centric. Duplicating logic between Rust and Python creates maintenance burden. Rust compile times slow iteration.
**Do this instead:** Rust does exactly three things: (1) manage the Python sidecar lifecycle, (2) proxy IPC between frontend and backend, (3) provide native OS access (file dialogs, notifications, tray).

### Anti-Pattern 4: Storing API Keys in Plain SQLite

**What people do:** Save OpenAI/Anthropic API keys directly in SQLite as plain text.
**Why it is wrong:** Anyone with file system access can read the keys.
**Do this instead:** Use the OS keychain via Tauri's `tauri-plugin-stronghold` or `tauri-plugin-os` for secure credential storage. Fall back to encrypted storage if keychain is unavailable.

### Anti-Pattern 5: Unbounded Conversation Context

**What people do:** Send the entire conversation history to the LLM on every message.
**Why it is wrong:** Hits token limits, costs explode, responses slow down, eventually breaks entirely.
**Do this instead:** Implement a context window strategy from day one. Sliding window (last N messages) for MVP, with summarization of older messages for v2.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| OpenAI API | Async HTTP via `openai` Python SDK | Streaming via `stream=True`, handle rate limits with exponential backoff |
| Anthropic API | Async HTTP via `anthropic` Python SDK | Streaming via `stream()` context manager, different message format from OpenAI |
| MCP Servers | stdio or HTTP per MCP spec via Python MCP SDK | Each personality can have multiple MCP servers; lifecycle tied to personality activation |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Vue <-> Rust | Tauri IPC (invoke for request/response, events for streaming) | Type-safe with TypeScript bindings generated from Rust |
| Rust <-> Python | HTTP (REST + SSE) on localhost | Random port, discovered at startup. Health check endpoint recommended |
| Python API <-> Core | Direct Python imports (same process) | Clean module boundaries, but no network overhead |
| Orchestrator <-> LLM Providers | Async Python calls | Provider abstraction layer normalizes OpenAI vs Anthropic differences |
| Orchestrator <-> MCP | Python MCP SDK client | MCP servers are external processes; manage connection lifecycle carefully |

## Build Order (Dependency Graph)

This is the critical output for roadmap planning. Components must be built in an order that respects dependencies:

```
Phase 1: Foundation (no AI yet)
├── Python FastAPI skeleton with health endpoint
├── Tauri shell with sidecar launch (starts Python, reads port)
├── Vue 3 app shell with basic layout
├── Tauri IPC: one command proxied end-to-end (proof of life)
└── SQLite schema + basic CRUD (projects, personalities)

Phase 2: Personality System (still no AI)
├── Personality CRUD (create, edit, delete, list)
├── Project management (create, assign personalities)
├── Vue UI: personality cards, editor, project selector
└── Pinia stores wired to backend via Tauri

Phase 3: Single-Agent Chat (one personality responds)
├── LLM provider abstraction (OpenAI first)
├── Basic chat: send message, get streaming response
├── SSE pipeline: Python -> Rust -> Vue
├── Message persistence in SQLite
└── Settings page for API keys

Phase 4: Multi-Agent Orchestration
├── Relevance evaluation engine
├── Multi-personality response flow
├── @mention routing
├── Token/message limit tracking
├── Personality detail panel (live stats)
└── Anthropic provider (second provider)

Phase 5: Knowledge and MCP
├── Knowledge attachment (files/links per personality)
├── Context injection into prompts
├── MCP client integration
├── MCP server config per personality
└── Context window management (sliding window)

Phase 6: Polish
├── Error handling, retry logic, graceful degradation
├── OS keychain for API key storage
├── App packaging (PyInstaller bundle inside Tauri)
└── Conversation management (history, search, delete)
```

**Build order rationale:**
- Phase 1 must come first because every subsequent phase depends on the three-tier communication working
- Phase 2 before Phase 3 because AI responses need personalities to exist
- Phase 3 before Phase 4 because multi-agent builds on single-agent streaming
- Phase 5 after Phase 4 because knowledge/MCP enhance personalities that are already working
- Phase 6 last because polish requires a working system to polish

## Sources

- Tauri v2 documentation (sidecar, IPC, plugins) -- from training data, MEDIUM confidence
- FastAPI documentation (streaming, SSE, WebSocket) -- from training data, HIGH confidence
- Vue 3 + Pinia patterns -- from training data, HIGH confidence
- Multi-agent orchestration patterns -- from training data and common architectural patterns, MEDIUM confidence
- MCP protocol specification -- from training data, MEDIUM confidence

---
*Architecture research for: Troop - Multi-agent AI chat desktop app*
*Researched: 2026-03-11*
