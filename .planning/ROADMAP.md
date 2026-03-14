# Roadmap: Troop

## Overview

Troop delivers a desktop AI collaboration app where users assemble specialized AI personalities and converse with them in a group chat. The build order layers complexity deliberately: establish the three-tier IPC foundation, build personality and project management without AI, prove streaming chat with a single personality, add multi-agent orchestration (the core differentiator), integrate knowledge and MCP tools, then polish for distribution. Each phase delivers a coherent, verifiable capability that the next phase builds on.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation and Infrastructure** - Three-tier app skeleton with IPC, SQLite, API key management, and dark mode (completed 2026-03-12)
- [x] **Phase 2: Personality and Project Management** - Full personality CRUD, project management, and split-panel UI layout (completed 2026-03-12)
- [x] **Phase 3: Single-Agent Streaming Chat** - Working chat with one personality streaming responses in real-time (completed 2026-03-12)
- [ ] **Phase 4: Multi-Agent Orchestration** - Group chat with relevance-based routing, mentions, toggles, and per-personality monitoring (gap closure in progress)
- [x] **Phase 5: Knowledge and MCP Integration** - File/link knowledge attachment and MCP tool configuration per personality (completed 2026-03-13)
- [ ] **Phase 6: Polish and Distribution** - Message editing, conversation export/search, keyboard shortcuts, and command palette

## Phase Details

### Phase 1: Foundation and Infrastructure
**Goal**: Users can launch the app, configure API keys, and the entire three-tier stack (Vue to Tauri to Python) communicates end-to-end
**Depends on**: Nothing (first phase)
**Requirements**: FOUND-01, FOUND-02, FOUND-03, FOUND-04, FOUND-05, SETT-01, SETT-02, SETT-03, UIUX-03
**Success Criteria** (what must be TRUE):
  1. App launches to a dark-mode-capable shell with Vue 3 frontend rendering inside a Tauri window
  2. A command sent from the Vue frontend reaches the Python backend and a response displays in the UI
  3. User can enter OpenAI and Anthropic API keys on a settings page, keys are validated and stored securely
  4. App starts and quits cleanly on a machine without Python pre-installed
  5. SQLite database is created automatically on first launch with WAL mode enabled
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md -- Scaffold Tauri 2 + Vue 3 app with shadcn-vue, dark mode, app shell, and splash screen
- [x] 01-02-PLAN.md -- Python FastAPI backend with SQLite, sidecar lifecycle, and end-to-end IPC
- [x] 01-03-PLAN.md -- Settings page with API key management, dark mode toggle, and first-launch flow

### Phase 2: Personality and Project Management
**Goal**: Users can build a library of AI personalities and organize them into projects, all visible in the split-panel layout
**Depends on**: Phase 1
**Requirements**: PERS-01, PERS-02, PERS-03, PERS-04, PROJ-01, PROJ-02, PROJ-03, UIUX-01, UIUX-02
**Success Criteria** (what must be TRUE):
  1. User can create a personality with name, avatar, system prompt, and model selection (OpenAI/Anthropic)
  2. User can edit and delete existing personalities from a persistent library
  3. User can create multiple projects and assign/remove personalities from each project
  4. Split-panel UI shows personality cards on the left and a chat area on the right, with a detail panel below the personality list
**Plans**: 4 plans

Plans:
- [x] 02-01-PLAN.md -- Backend schema, personality/project/refine CRUD endpoints, TypeScript types
- [x] 02-02-PLAN.md -- Split-panel layout, project store, sidebar project switcher, first-launch flow
- [x] 02-03-PLAN.md -- Personality store, card/list/detail components, create/edit modal with prompt refinement
- [x] 02-04-PLAN.md -- Wire components into layout, end-to-end verification checkpoint

### Phase 3: Single-Agent Streaming Chat
**Goal**: Users can have a real-time streaming conversation with a single personality that persists across app restarts
**Depends on**: Phase 2
**Requirements**: CHAT-01, CHAT-02, CHAT-03, CHAT-07, CHAT-08
**Success Criteria** (what must be TRUE):
  1. User can send a message and see a personality's response stream in token-by-token in real-time
  2. Each personality response appears as a distinct message with the personality's avatar and name
  3. Conversation history persists in SQLite and reloads when the app restarts
  4. Messages render markdown with syntax-highlighted code blocks and a copy button
**Plans**: 3 plans

Plans:
- [x] 03-01-PLAN.md -- Backend: conversation/message CRUD + SSE streaming endpoint for OpenAI/Anthropic
- [x] 03-02-PLAN.md -- Frontend foundation: types, stores, composables (streaming, auto-scroll, markdown renderer)
- [x] 03-03-PLAN.md -- Chat UI components wired into SplitLayout with full streaming orchestration

### Phase 4: Multi-Agent Orchestration
**Goal**: Users can converse with multiple personalities simultaneously, each responding based on relevance to the message
**Depends on**: Phase 3
**Requirements**: CHAT-04, CHAT-05, CHAT-06, CHAT-09, PERS-07, PERS-08, PERS-09
**Success Criteria** (what must be TRUE):
  1. Multiple personalities evaluate message relevance and only those with relevant expertise respond
  2. User can @mention a specific personality to direct a question to it, overriding relevance checks
  3. User can toggle personalities on/off mid-conversation and set token/message limits that silence a personality when hit
  4. One personality's API failure does not prevent other personalities from responding
  5. User can view a personality detail panel showing logs, token usage, model info, and current activity status
**Plans**: 5 plans

Plans:
- [x] 04-01-PLAN.md -- Backend: schema migrations, relevance service, multiplexed SSE orchestration endpoint, tests
- [x] 04-02-PLAN.md -- Frontend: types, orchestration store, multi-stream message store, orchestration composable
- [x] 04-03-PLAN.md -- UI: PersonalityCard toggle/activity/limits, ChatPanel multi-agent rewrite, verification
- [x] 04-04-PLAN.md -- @mention system: detection, autocomplete popup, chip rendering in messages
- [ ] 04-05-PLAN.md -- Gap closure: backend usage-load and usage-reset endpoints for ActivityPanel persistence

### Phase 5: Knowledge and MCP Integration
**Goal**: Users can enhance personalities with attached knowledge files and MCP tool access for deeper specialization
**Depends on**: Phase 4
**Requirements**: PERS-05, PERS-06, CHAT-11
**Success Criteria** (what must be TRUE):
  1. User can attach files and links to a personality that get injected as context during conversations
  2. User can configure MCP servers per personality for both live tool calling and context injection
  3. Chat-level tools (web fetch/crawl) preprocess links and URLs before personalities respond to the content
**Plans**: 3 plans

Plans:
- [x] 05-01-PLAN.md -- Backend: DB schema, crawl service, knowledge CRUD API, knowledge injection, URL preprocessing
- [x] 05-02-PLAN.md -- Backend: MCP config CRUD, MCP manager service, tool-use streaming loop in orchestrator
- [x] 05-03-PLAN.md -- Frontend: types, Knowledge/MCP tabs in modal, tool-call indicators, URL preview cards

### Phase 6: Polish and Distribution
**Goal**: Power-user features including message editing with regeneration, conversation export, full-text search via command palette, and keyboard shortcuts
**Depends on**: Phase 5
**Requirements**: CHAT-10, UIUX-04, UIUX-05, UIUX-06
**Success Criteria** (what must be TRUE):
  1. User can edit any user message inline and regenerate personality responses
  2. User can export conversations as markdown files
  3. User can search across conversation history and find past messages via Cmd+K command palette
  4. Keyboard shortcuts work for common actions (Cmd+K, Cmd+N, Cmd+E, Cmd+Shift+Backspace, Escape)
**Plans**: 4 plans

Plans:
- [x] 06-01-PLAN.md -- Backend: message mutation endpoints, FTS5 search migration + endpoint, markdown export endpoint
- [x] 06-02-PLAN.md -- Frontend: command palette (Cmd+K), keyboard shortcuts, export flow, search navigation
- [x] 06-03-PLAN.md -- Frontend: inline message editing with context menu, confirmation dialog, and regeneration flow
- [ ] 06-04-PLAN.md -- Gap closure: fix URL encoding bug in deleteMessagesAfter timestamp parameter

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation and Infrastructure | 3/3 | Complete   | 2026-03-12 |
| 2. Personality and Project Management | 4/4 | Complete   | 2026-03-12 |
| 3. Single-Agent Streaming Chat | 3/3 | Complete   | 2026-03-12 |
| 4. Multi-Agent Orchestration | 4/5 | Gap closure | - |
| 5. Knowledge and MCP Integration | 3/3 | Complete | 2026-03-13 |
| 6. Polish and Distribution | 3/4 | Gap closure | - |
