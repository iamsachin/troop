# Troop

## What This Is

Troop is a desktop AI collaboration app where users assemble a "troupe" of AI personalities — each with distinct expertise, system prompts, attached knowledge, and MCP tool access — and converse with them in a group chat. It's a Tauri app with a Vue 3 frontend and a Python backend, storing everything locally in SQLite.

## Core Value

Users can create specialized AI personalities and have them collaboratively answer questions in a group conversation, each contributing based on their expertise and relevance.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Create, edit, and delete AI personalities with custom system prompts, attached files/links, and knowledge ingestion
- [ ] Assign personalities to projects from a shared library
- [ ] Configure per-personality: model selection (OpenAI/Anthropic), MCP servers, token/message limits
- [ ] Split-panel UI: personality cards on the left, group chat on the right
- [ ] Relevance-based personality responses — each personality decides if a message is relevant before responding
- [ ] Threaded personality responses — each response appears as a separate message with avatar/name
- [ ] @mention specific personalities to direct questions to them
- [ ] Toggle personalities on/off mid-conversation
- [ ] Personality detail panel (bottom-left) showing logs, token usage, model info, and current activity
- [ ] Personality goes silent when token/message limit is hit (manual re-enable or next conversation)
- [ ] Multiple projects with separate conversations but shared personality library
- [ ] Settings page for OpenAI and Anthropic API key management
- [ ] MCP server configuration per personality — both live tool calling and context injection
- [ ] Local SQLite storage for all data (projects, personalities, conversations)
- [ ] Tauri desktop app shell with Vue 3 frontend and Python backend

### Out of Scope

- Cloud sync or remote storage — local-only for v1
- Mobile app — desktop-only
- Voice input/output — text-only
- Real-time collaboration between human users — single-user app
- Personality marketplace or sharing — build your own only

## Context

- The app name is "Troop" (as in a troupe of personalities working together)
- Personalities are like specialized AI team members: a Designer, a Tester, a Devil's Advocate, etc.
- The Python backend is a full backend: AI orchestration, personality logic, conversation management, and storage
- MCP servers on personalities serve dual purpose: some tools for live use during conversation (web search, code execution, API calls), some for injecting additional context/data
- When a personality hits its contribution limit, it goes completely silent until manually re-enabled or a new conversation starts
- Each personality response appears as a distinct threaded message in the group chat, with the personality's avatar and name
- Personalities use relevance-based coordination: each one evaluates whether an incoming message is relevant to its expertise before deciding to respond

## Constraints

- **Desktop framework**: Tauri (Rust-based) — chosen for lightweight bundle and performance
- **Frontend**: Vue 3
- **Backend**: Python — handles all AI orchestration, personality management, conversation logic, storage
- **Storage**: Local SQLite — fully offline-capable
- **AI Providers**: OpenAI and Anthropic (user provides API keys)
- **MCP**: Standard MCP protocol for tool/context server integration

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Tauri over Electron | Lighter weight, better performance, smaller bundles | — Pending |
| Relevance-based personality responses | Prevents noise — personalities only speak when relevant | — Pending |
| Shared personality library across projects | Reuse personalities without re-creating per project | — Pending |
| Full Python backend | Centralize AI orchestration and business logic server-side | — Pending |
| Local SQLite storage | Privacy-first, no cloud dependency, simpler architecture | — Pending |
| Threaded personality responses | Clear attribution, easy to follow who said what | — Pending |

---
*Last updated: 2026-03-11 after initialization*
