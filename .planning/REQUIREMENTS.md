# Requirements: Troop

**Defined:** 2026-03-11
**Core Value:** Users can create specialized AI personalities and have them collaboratively answer questions in a group conversation, each contributing based on their expertise and relevance.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Foundation

- [x] **FOUND-01**: Tauri 2 desktop app shell launches with Vue 3 frontend
- [x] **FOUND-02**: Python FastAPI backend runs as managed sidecar process
- [x] **FOUND-03**: Three-tier IPC communication works end-to-end (Vue → Tauri → Python → response)
- [x] **FOUND-04**: SQLite database with WAL mode for all local storage
- [x] **FOUND-05**: App starts and quits cleanly on machines without Python installed

### Personality Management

- [x] **PERS-01**: User can create a personality with name, avatar, and system prompt
- [x] **PERS-02**: User can select AI model (OpenAI/Anthropic) per personality
- [x] **PERS-03**: User can edit an existing personality's configuration
- [x] **PERS-04**: User can delete a personality from the library
- [x] **PERS-05**: User can attach files and links to a personality for context injection
- [x] **PERS-06**: User can configure MCP servers per personality for tool access and context
- [x] **PERS-07**: User can set token/message limits per personality
- [x] **PERS-08**: Personality goes silent when limit is hit until manually re-enabled or next conversation
- [x] **PERS-09**: User can view personality activity panel showing logs, token usage, model info, and current status

### Projects

- [x] **PROJ-01**: User can create and switch between multiple projects
- [x] **PROJ-02**: User can assign personalities from shared library to a project
- [x] **PROJ-03**: User can remove personalities from a project

### Group Chat

- [x] **CHAT-01**: User can send messages in a project's group chat
- [x] **CHAT-02**: Active personalities respond with streaming tokens in real-time
- [x] **CHAT-03**: Each personality's response appears as a separate threaded message with avatar and name
- [x] **CHAT-04**: Personalities use relevance-based routing — each decides if a message is relevant before responding
- [x] **CHAT-05**: User can @mention specific personalities to direct questions to them
- [x] **CHAT-06**: User can toggle personalities on/off mid-conversation
- [x] **CHAT-07**: Conversation history persists in SQLite across app restarts
- [x] **CHAT-08**: Messages render markdown with syntax-highlighted code blocks and copy button
- [x] **CHAT-09**: Per-personality error handling — one failed API call does not break the whole chat
- [x] **CHAT-10**: User can edit their last message and regenerate personality responses
- [x] **CHAT-11**: Chat-level tools (web fetch/crawl) preprocess links/URLs before personalities react to the content

### Settings

- [x] **SETT-01**: User can configure OpenAI API key with validation
- [x] **SETT-02**: User can configure Anthropic API key with validation
- [x] **SETT-03**: API keys stored securely (OS keychain)

### UI/UX

- [x] **UIUX-01**: Split-panel layout — personality cards on left, group chat on right
- [ ] ~~**UIUX-02**: Personality detail panel in bottom-left showing activity for selected personality~~ — **Deferred**: removed per user preference during Phase 2 review; double-click opens edit modal instead
- [x] **UIUX-03**: Dark mode support
- [x] **UIUX-04**: Keyboard shortcuts for common actions (send, new conversation)
- [x] **UIUX-05**: Export conversations as markdown or text
- [x] **UIUX-06**: Search across conversation history

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Enhanced Chat

- **CHAT-V2-01**: Conversation branching/forking at any point
- **CHAT-V2-02**: Personality response ordering control (configure who responds first)

### Additional Providers

- **PROV-V2-01**: Google Gemini model support
- **PROV-V2-02**: Local model support via Ollama

### Sharing

- **SHARE-V2-01**: Export/import personality configs as JSON
- **SHARE-V2-02**: Personality templates/starter library

### Knowledge

- **KNOW-V2-01**: RAG-based knowledge retrieval for large document sets

## Out of Scope

| Feature | Reason |
|---------|--------|
| Inter-personality autonomous conversation | Runaway API costs, infinite loops, incoherent output — human-in-the-loop is the product |
| Cloud sync / account system | Massive scope increase, security concerns, server costs — local export/import for v1 |
| Personality marketplace / sharing | Quality control nightmare, prompt injection risks, legal questions |
| Voice input/output | Complex STT/TTS integration, multi-personality voice is confusing — text-only |
| Real-time multi-user collaboration | Completely different architecture — single-user desktop app |
| Plugin/extension system | MCP is already the extension mechanism for tools |
| LangChain/LangGraph/CrewAI frameworks | Wrong paradigm for human-in-the-loop orchestration — direct SDKs with custom orchestrator |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| FOUND-01 | Phase 1 | Complete |
| FOUND-02 | Phase 1 | Complete |
| FOUND-03 | Phase 1 | Complete |
| FOUND-04 | Phase 1 | Complete |
| FOUND-05 | Phase 1 | Complete |
| SETT-01 | Phase 1 | Complete |
| SETT-02 | Phase 1 | Complete |
| SETT-03 | Phase 1 | Complete |
| UIUX-03 | Phase 1 | Complete |
| PERS-01 | Phase 2 | Complete |
| PERS-02 | Phase 2 | Complete |
| PERS-03 | Phase 2 | Complete |
| PERS-04 | Phase 2 | Complete |
| PROJ-01 | Phase 2 | Complete |
| PROJ-02 | Phase 2 | Complete |
| PROJ-03 | Phase 2 | Complete |
| UIUX-01 | Phase 2 | Complete |
| UIUX-02 | Phase 2 | Deferred |
| CHAT-01 | Phase 3 | Complete |
| CHAT-02 | Phase 3 | Complete |
| CHAT-03 | Phase 3 | Complete |
| CHAT-07 | Phase 3 | Complete |
| CHAT-08 | Phase 3 | Complete |
| CHAT-04 | Phase 4 | Complete |
| CHAT-05 | Phase 4 | Complete |
| CHAT-06 | Phase 4 | Complete |
| CHAT-09 | Phase 4 | Complete |
| PERS-07 | Phase 4 | Complete |
| PERS-08 | Phase 4 | Complete |
| PERS-09 | Phase 4 | Complete |
| PERS-05 | Phase 5 | Complete |
| PERS-06 | Phase 5 | Complete |
| CHAT-11 | Phase 5 | Complete |
| CHAT-10 | Phase 6 | Complete |
| UIUX-04 | Phase 6 | Complete |
| UIUX-05 | Phase 6 | Complete |
| UIUX-06 | Phase 6 | Complete |

**Coverage:**
- v1 requirements: 37 total
- Mapped to phases: 37
- Unmapped: 0

---
*Requirements defined: 2026-03-11*
*Last updated: 2026-03-11 after roadmap creation*
