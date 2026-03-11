# Feature Research

**Domain:** Multi-agent AI collaboration / group chat desktop app
**Researched:** 2026-03-11
**Confidence:** MEDIUM (based on training data through May 2025; web search unavailable for verification of latest competitors)

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Conversation history & persistence | Every chat app stores history; users expect to resume conversations | LOW | SQLite handles this; include search within conversations |
| Streaming responses | ChatGPT/Claude set the expectation; non-streaming feels broken | MEDIUM | Must stream per-personality in parallel or sequentially; UI must handle multiple simultaneous streams |
| Markdown rendering in messages | AI outputs markdown (code blocks, lists, headers); raw text looks wrong | LOW | Use a markdown renderer (e.g., markdown-it); support code syntax highlighting |
| Code block copy button | Universal in AI chat UIs; users copy code constantly | LOW | One-click copy on every code block |
| Personality CRUD (create/read/update/delete) | Core to the product; must be frictionless | MEDIUM | System prompt editor, avatar picker, model selector, knowledge attachment |
| Multi-model support (OpenAI + Anthropic) | Users have preferences and different API keys; lock-in to one provider is a dealbreaker | MEDIUM | Abstract provider behind unified interface; handle different token counting, rate limits, error shapes |
| API key management | Users bring their own keys; must be easy to configure and validate | LOW | Settings page with key validation (test call), secure local storage |
| Conversation context window management | AI models have token limits; users don't want to think about it | HIGH | Automatic truncation/summarization of conversation history per personality; show remaining context budget |
| Error handling & retry | API calls fail (rate limits, network, bad keys); must degrade gracefully | MEDIUM | Per-personality error states, retry with backoff, clear error messages |
| Export conversations | Users want to save/share conversations as text, markdown, or PDF | LOW | Export full conversation or selected messages |
| Dark mode | Every desktop app in 2026; light-only feels unfinished | LOW | Tauri + Vue makes this straightforward with CSS variables |
| Keyboard shortcuts | Power users expect Cmd+Enter to send, Cmd+N for new conversation, etc. | LOW | Standard shortcuts for common actions |
| Message editing & regeneration | Users expect to edit their last message and regenerate responses | MEDIUM | Must re-trigger relevant personalities on edit; handle conversation branching or simple overwrite |

### Differentiators (Competitive Advantage)

Features that set Troop apart from single-agent AI chat apps and generic multi-model wrappers.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Relevance-based auto-routing | Personalities self-select whether to respond based on expertise; reduces noise, creates natural multi-expert conversations | HIGH | This is Troop's core differentiator. Requires a fast relevance check (cheap model call or embedding similarity) before full response generation. Must feel snappy -- users should not wait for N relevance checks sequentially |
| Per-personality MCP tool integration | Each personality gets unique tools (web search, code exec, API access); creates truly specialized agents, not just different prompts | HIGH | MCP server lifecycle management per personality; tool result rendering in chat; error isolation so one broken tool doesn't crash the conversation |
| Personality library shared across projects | Build once, use everywhere; reuse your "Code Reviewer" across all coding projects | MEDIUM | Library management UI, assign/unassign from projects, personality versioning (optional) |
| @mention targeting | Direct a question to specific personalities; override relevance routing | LOW | Parse @mentions in input, route only to mentioned personalities, visual autocomplete |
| Per-personality token/message budgets | Control cost and verbosity; personality goes silent at limit | MEDIUM | Real-time token counting, budget display in personality card, manual re-enable |
| Personality activity dashboard | See what each personality is doing in real-time: thinking, calling tools, responding, silent | MEDIUM | Bottom panel showing per-personality status, token usage, response logs; useful for debugging and understanding behavior |
| Knowledge attachment per personality | Attach files/links that get injected into personality context; true specialization beyond system prompts | HIGH | File parsing (PDF, code, text), chunking, retrieval strategy (full inject vs RAG), storage management |
| Conversation branching / forking | Fork a conversation at any point to explore different directions | HIGH | Tree-structured conversation storage; UI to navigate branches; each branch maintains its own personality states |
| Personality response ordering control | Configure which personalities respond first (e.g., "Researcher before Writer") or let them respond in parallel | MEDIUM | Dependency chain configuration; parallel vs sequential execution modes |
| Drag-and-drop personality composition | Drag personalities into a project to assemble a team; visual team building | LOW | Nice UX polish; makes the "assemble your team" concept tangible |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems for Troop specifically.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Inter-personality conversation (agents talking to each other) | "Let the Designer and Developer debate!" | Runaway API costs, infinite loops, incoherent output, very hard to make useful. AutoGPT-style loops have consistently underdelivered. | Let users orchestrate: ask a question, see multiple perspectives, then ask a follow-up. Human-in-the-loop is the product, not autonomous agents. |
| Cloud sync / account system | "Access my personalities from anywhere" | Massive scope increase, security concerns with API keys, server costs, auth system needed. Delays launch by months. | Local export/import of personality configs as JSON files. Cloud sync is a v2+ feature if validated. |
| Personality marketplace / sharing | "Download community personalities" | Quality control nightmare, prompt injection risks, support burden, legal questions around shared prompts. | Export/import personality configs as shareable JSON. Let users share via GitHub/forums organically. |
| Voice input/output | "Talk to my AI team" | Complex (STT/TTS integration), multi-personality voice is confusing, accessibility is better solved with screen readers. Focus resources elsewhere. | Text-only with excellent keyboard UX. Voice is a v3 exploration. |
| Real-time multi-user collaboration | "My team should all chat with the same AI troop" | Completely different architecture (WebSocket server, auth, conflict resolution, presence). Turns a desktop app into a SaaS product. | Single-user desktop app. If collaborative use cases emerge, explore shared-screen / presentation mode first. |
| Auto-generated personality suggestions | "AI should suggest what personalities I need" | Mediocre results, creates expectation that auto-config works well, undermines the craft of personality building which is the core UX. | Provide 5-10 starter personality templates (Code Reviewer, Writer, Researcher, Devil's Advocate, etc.) that users can customize. |
| RAG with vector database | "Semantic search over my documents" | Significant complexity (embedding pipeline, vector DB, chunk management, retrieval tuning). Overkill for v1 where most personalities have small, focused knowledge sets. | Simple full-text injection of attached files into context. RAG is a v2 feature when users have knowledge sets too large for context windows. |
| Plugin/extension system | "Let users build their own features" | Massive API surface to maintain, security sandbox needed, documentation burden, locks you into backwards compatibility. | MCP is already the extension mechanism for tools. Keep the app's feature surface controlled. |

## Feature Dependencies

```
[API Key Management]
    └──requires──> [Settings Infrastructure]

[Personality CRUD]
    └──requires──> [SQLite Storage Layer]
    └──requires──> [System Prompt Editor]

[Group Chat Conversation]
    └──requires──> [Personality CRUD]
    └──requires──> [Multi-Model Provider Abstraction]
    └──requires──> [Streaming Response Infrastructure]
    └──requires──> [Conversation History / Persistence]

[Relevance-Based Routing]
    └──requires──> [Group Chat Conversation]
    └──requires──> [Personality System Prompts]

[@Mention Targeting]
    └──requires──> [Group Chat Conversation]
    └──enhances──> [Relevance-Based Routing] (overrides it)

[MCP Tool Integration]
    └──requires──> [Personality CRUD]
    └──requires──> [MCP Server Lifecycle Management]
    └──enhances──> [Group Chat Conversation]

[Knowledge Attachment]
    └──requires──> [Personality CRUD]
    └──requires──> [File Parsing Pipeline]
    └──enhances──> [Relevance-Based Routing] (more context = better relevance)

[Token Budget Management]
    └──requires──> [Group Chat Conversation]
    └──requires──> [Token Counting per Provider]

[Personality Activity Dashboard]
    └──requires──> [Group Chat Conversation]
    └──enhances──> [Token Budget Management]
    └──enhances──> [MCP Tool Integration] (shows tool calls)

[Export Conversations]
    └──requires──> [Conversation History / Persistence]

[Conversation Branching]
    └──requires──> [Conversation History / Persistence]
    └──conflicts──> simple linear conversation model (must choose tree structure early or retrofit is painful)
```

### Dependency Notes

- **Relevance-Based Routing requires Group Chat Conversation:** You need the basic multi-personality chat working before adding relevance filtering on top.
- **@Mention enhances/overrides Relevance Routing:** Mentions bypass relevance checks, so the routing system must support explicit overrides.
- **Knowledge Attachment enhances Relevance Routing:** Richer personality context improves relevance determination accuracy.
- **Conversation Branching conflicts with linear history:** If branching is desired in v1.x, the conversation storage schema must be tree-structured from the start. Retrofitting linear to tree is painful.
- **MCP Tool Integration requires lifecycle management:** MCP servers must be started, stopped, and health-checked per personality. This is infrastructure that must exist before tool calls work.

## MVP Definition

### Launch With (v1)

Minimum viable product -- validate that multi-personality group chat is useful.

- [ ] Personality CRUD with system prompts and model selection -- the core building block
- [ ] Project creation with personality assignment from library -- organize personalities into teams
- [ ] Group chat with streaming responses from multiple personalities -- the core experience
- [ ] Basic relevance-based routing (even a simple implementation) -- the key differentiator, must be present to test the hypothesis
- [ ] @mention specific personalities -- escape hatch when relevance routing misses
- [ ] Toggle personalities on/off mid-conversation -- basic control
- [ ] Conversation history and persistence in SQLite -- users must not lose conversations
- [ ] API key management for OpenAI and Anthropic -- required to function
- [ ] Markdown rendering with code block copy -- baseline chat UX
- [ ] Streaming responses -- non-negotiable UX expectation
- [ ] Error handling per personality -- one failed API call must not break the whole chat
- [ ] Dark mode -- low effort, high impact on perceived quality

### Add After Validation (v1.x)

Features to add once core multi-personality chat is validated as useful.

- [ ] MCP tool integration per personality -- add when users want personalities that DO things, not just talk
- [ ] Knowledge attachment (file upload, context injection) -- add when users want deeper specialization
- [ ] Per-personality token/message budgets -- add when users report cost concerns or verbosity issues
- [ ] Personality activity dashboard (logs, token usage, status) -- add when users want to understand/debug personality behavior
- [ ] Export conversations (markdown, text) -- add when users want to share or archive
- [ ] Message editing and response regeneration -- add when users express frustration with conversation flow
- [ ] Personality response ordering configuration -- add when sequential expert consultation patterns emerge
- [ ] Conversation search -- add as conversation volume grows

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] Conversation branching / forking -- complex storage and UI; defer until conversation patterns are understood
- [ ] RAG-based knowledge retrieval -- defer until knowledge sets exceed context windows
- [ ] Local export/import of personality configs -- defer until users want to share/backup
- [ ] Additional AI providers (Google Gemini, local models via Ollama) -- defer until provider diversity is validated as needed
- [ ] Personality templates / starter library -- nice onboarding, but manual creation is fine for early adopters

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Personality CRUD | HIGH | MEDIUM | P1 |
| Group chat with streaming | HIGH | HIGH | P1 |
| Relevance-based routing | HIGH | HIGH | P1 |
| @mention targeting | HIGH | LOW | P1 |
| Conversation persistence | HIGH | LOW | P1 |
| API key management | HIGH | LOW | P1 |
| Markdown rendering | HIGH | LOW | P1 |
| Error handling per personality | HIGH | MEDIUM | P1 |
| Toggle personalities on/off | MEDIUM | LOW | P1 |
| Dark mode | MEDIUM | LOW | P1 |
| MCP tool integration | HIGH | HIGH | P2 |
| Knowledge attachment | HIGH | HIGH | P2 |
| Token budget management | MEDIUM | MEDIUM | P2 |
| Personality activity dashboard | MEDIUM | MEDIUM | P2 |
| Export conversations | MEDIUM | LOW | P2 |
| Message edit / regeneration | MEDIUM | MEDIUM | P2 |
| Conversation search | MEDIUM | MEDIUM | P2 |
| Response ordering config | LOW | MEDIUM | P3 |
| Conversation branching | MEDIUM | HIGH | P3 |
| Additional AI providers | MEDIUM | MEDIUM | P3 |
| Personality templates | LOW | LOW | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

## Competitor Feature Analysis

| Feature | TypingMind | Poe | ChatGPT (GPTs) | Claude Projects | Troop Approach |
|---------|------------|-----|-----------------|-----------------|----------------|
| Multiple AI models | Yes, model switcher | Yes, per-bot | GPT models only | Claude models only | Yes, per-personality model selection |
| Custom system prompts | Yes, "characters" | Yes, bot creation | Yes, GPT Builder | Yes, project instructions | Yes, per-personality with rich editor |
| Group chat with multiple AIs | No (one at a time) | No (one at a time) | No | No | **Yes -- core differentiator** |
| Relevance-based routing | N/A | N/A | N/A | N/A | **Yes -- unique feature** |
| Tool/plugin integration | Plugins system | Limited | GPT Actions | MCP (limited) | MCP per-personality |
| Knowledge/file upload | Per chat | Per bot (limited) | Per GPT | Per project | Per personality |
| Local/desktop app | Yes (web, self-host option) | No (web) | No (web) | No (web) | Yes (Tauri desktop) |
| Conversation export | Yes | Limited | Yes | Yes | Yes |
| API key BYO | Yes | No (subscription) | No (subscription) | No (subscription) | Yes (BYO keys) |
| Privacy / local storage | Self-host option | No | No | No | **Yes -- fully local SQLite** |

**Key competitive insight:** No major competitor offers multi-personality group chat with relevance-based routing. The closest experiences are switching between different bots/GPTs one at a time. Troop's core differentiator -- multiple AI experts responding in a single conversation thread based on relevance -- is genuinely novel in the consumer/prosumer space.

**Secondary differentiator:** Fully local, privacy-first, BYO API keys. This positions Troop for power users and privacy-conscious professionals who don't want their conversations on someone else's servers.

## Sources

- Training data analysis of TypingMind, Poe, ChatGPT Custom GPTs, Claude Projects, and Character.AI feature sets (through May 2025)
- Training data on MCP protocol capabilities and ecosystem adoption
- Training data on multi-agent framework patterns (AutoGPT, CrewAI, LangGraph)
- NOTE: Web search was unavailable during this research. Confidence is MEDIUM -- the competitive landscape may have shifted since May 2025. Recommend verifying competitor features before finalizing roadmap.

---
*Feature research for: Multi-agent AI collaboration / group chat desktop app*
*Researched: 2026-03-11*
