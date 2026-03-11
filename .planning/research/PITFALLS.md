# Pitfalls Research

**Domain:** Multi-agent AI chat desktop app (Tauri + Vue 3 + Python + SQLite)
**Researched:** 2026-03-11
**Confidence:** MEDIUM (training data only -- web search unavailable; pitfalls are well-established patterns)

## Critical Pitfalls

### Pitfall 1: Tauri-Python IPC Bottleneck

**What goes wrong:**
Tauri communicates with its frontend via IPC commands. Adding a Python backend means a second communication layer: Tauri (Rust) spawns Python as a sidecar process and communicates via stdin/stdout, HTTP, or a socket. This double-hop (Vue -> Tauri Rust -> Python sidecar) introduces latency, serialization overhead, and a fragile process lifecycle. Developers often discover mid-project that sidecar management (startup, crash recovery, shutdown) is far more complex than expected.

**Why it happens:**
Tauri's sidecar API is designed for lightweight helper processes, not full application backends. Python's startup time is slow (1-3 seconds for imports), and there's no built-in health checking or restart logic. Developers prototype with subprocess spawning and never build proper lifecycle management.

**How to avoid:**
- Use an HTTP server (FastAPI/uvicorn) in the Python sidecar, not raw stdin/stdout. HTTP gives you timeouts, retries, and health checks for free.
- Implement a health check endpoint that the Tauri Rust layer polls on startup before declaring "ready."
- Build a process supervisor in Rust that restarts the Python process on crash with exponential backoff.
- Bundle Python using PyInstaller or cx_Freeze into a standalone binary to eliminate Python environment dependency on user machines.
- Define a clean shutdown protocol: Tauri sends shutdown signal, Python flushes SQLite WAL, then exits.

**Warning signs:**
- "It works on my machine but not on yours" -- Python environment differences
- Intermittent "connection refused" errors in dev -- sidecar not ready yet
- App hangs on quit -- Python process not terminating cleanly
- Growing frustration with sidecar startup time during development

**Phase to address:**
Phase 1 (Foundation). The IPC layer is load-bearing infrastructure. Getting this wrong means rewriting the communication layer later, which touches every feature.

---

### Pitfall 2: Uncontrolled Parallel LLM Calls Causing Cost Explosion and Race Conditions

**What goes wrong:**
When a user sends a message, multiple personalities evaluate relevance and potentially respond. A naive implementation fires N parallel API calls (one per active personality). With 5-8 personalities, each message triggers 5-8 LLM calls just for relevance checks, then additional calls for actual responses. Costs spiral. Worse, responses arrive out of order, creating confusing UX where a less-relevant personality responds first and a highly-relevant one appears 10 seconds later.

**Why it happens:**
Developers build the single-personality flow first (user message -> one AI response), then bolt on multi-personality support by looping. They don't design for orchestration from the start. The "relevance check" step is often an afterthought added when users complain about noise.

**How to avoid:**
- Design the orchestration pipeline from day one: message -> relevance evaluation (batched or sequential) -> ranked response generation -> ordered delivery.
- Implement a concurrency limiter: max 2-3 simultaneous LLM calls regardless of personality count.
- Use a cheaper/faster model (e.g., GPT-4o-mini, Claude Haiku) for relevance checks, not the personality's main model.
- Stream responses in deterministic order (by relevance score), not by arrival time.
- Implement per-conversation cost tracking from the start, not as a late addition.

**Warning signs:**
- API costs during testing are unexpectedly high
- Chat feels "chaotic" with responses appearing in random order
- Rate limit errors from OpenAI/Anthropic during normal use
- Users complaining that irrelevant personalities keep chiming in

**Phase to address:**
Phase 2 (AI Orchestration). Must be the explicit focus of a dedicated phase, not something layered onto basic chat.

---

### Pitfall 3: SQLite Concurrent Write Contention from Streaming Responses

**What goes wrong:**
Multiple personality responses stream tokens simultaneously. Each token or chunk needs to be persisted (for conversation history). SQLite allows only one writer at a time. With 3-4 personalities streaming simultaneously, write contention causes "database is locked" errors, dropped tokens, or corrupted conversation state.

**Why it happens:**
SQLite works brilliantly for single-writer scenarios. Developers test with one personality and it's fast. Adding concurrent streaming reveals the write bottleneck. WAL mode helps but doesn't eliminate the problem under heavy concurrent writes.

**How to avoid:**
- Enable WAL (Write-Ahead Logging) mode on SQLite from the start -- this is mandatory, not optional.
- Batch writes: buffer streaming tokens in memory and flush to SQLite periodically (every 500ms or every 50 tokens), not per-token.
- Use a single writer thread/coroutine that serializes all database writes through a queue.
- Store in-progress streaming content in memory only; persist the complete message once streaming finishes.
- Keep a separate connection pool config: one write connection, multiple read connections.

**Warning signs:**
- "database is locked" errors in logs
- Missing tokens or gaps in saved conversation history
- App slows down noticeably when multiple personalities respond simultaneously
- Conversation history doesn't match what was displayed in the UI

**Phase to address:**
Phase 1 (Foundation) for WAL mode and write architecture. Phase 2 (AI Orchestration) for streaming-specific persistence patterns.

---

### Pitfall 4: Relevance Evaluation Becomes the Entire Latency Budget

**What goes wrong:**
The "relevance-based personality responses" feature requires each personality to evaluate whether to respond. If this is implemented as a full LLM call per personality, a group of 6 personalities adds 6 sequential (or parallel but rate-limited) API calls before any actual response begins. Users wait 3-8 seconds just for the system to decide WHO should respond, then wait again for the actual responses. Total latency: 10-20 seconds for a simple question.

**Why it happens:**
Relevance evaluation sounds simple ("just ask the LLM if this is relevant"), but each call has ~500ms-2s overhead from network latency alone. Developers don't realize the multiplicative effect until they test with a realistic number of personalities.

**How to avoid:**
- Use keyword/embedding-based relevance as a fast first pass (< 50ms). Only call the LLM for borderline cases.
- Cache relevance patterns: if a personality has responded to similar topics before, skip the LLM relevance check.
- Allow @mentions to bypass relevance checks entirely (the user already decided who should respond).
- Set a hard latency budget: relevance evaluation must complete within 2 seconds total, regardless of personality count.
- Consider a single "orchestrator" LLM call that evaluates all personalities' relevance at once, rather than N separate calls.

**Warning signs:**
- Time-to-first-response exceeds 5 seconds consistently
- Users start @mentioning everyone to bypass slow auto-selection
- Relevance API costs rival or exceed response API costs
- Users abandon conversations before responses arrive

**Phase to address:**
Phase 2 (AI Orchestration). This is the core UX differentiator and must be designed carefully, not hacked together.

---

### Pitfall 5: MCP Server Lifecycle Management Nightmare

**What goes wrong:**
Each personality can have its own MCP servers configured. MCP servers are separate processes (typically Node.js or Python scripts). With 6 personalities each having 1-2 MCP servers, that's 6-12 additional processes to manage alongside the Tauri app and Python backend. Processes crash silently, leak memory, hold ports, or fail to start. The app becomes a distributed systems problem disguised as a desktop app.

**Why it happens:**
MCP is designed for 1:1 client-server relationships. Running many MCP servers simultaneously on a desktop machine isn't the primary use case the protocol was designed for. Developers don't build process supervision because "it's just a local process."

**How to avoid:**
- Share MCP server instances across personalities where possible. If three personalities use the same web-search MCP server, run one instance, not three.
- Implement lazy loading: only start MCP servers when their personality is actually responding, not when the personality is assigned to a project.
- Build a process registry that tracks all running MCP servers with PIDs, health status, and memory usage.
- Set hard limits: max 4 concurrent MCP server processes. Queue or fail gracefully beyond that.
- Implement graceful degradation: if an MCP server fails, the personality responds without that tool rather than failing entirely.

**Warning signs:**
- Orphaned processes after app crash (check Activity Monitor / Task Manager)
- Memory usage climbing steadily during a session
- Ports already in use on app restart
- MCP tool calls timing out intermittently

**Phase to address:**
Phase 3 (MCP Integration). Dedicate a full phase to MCP, don't bolt it onto AI orchestration as a feature flag.

---

### Pitfall 6: Python Sidecar Packaging and Distribution Hell

**What goes wrong:**
Development works fine because Python is installed on the developer's machine. But shipping the app means either: (a) requiring users to install Python (terrible UX), (b) bundling a Python runtime (200+ MB), or (c) using PyInstaller/Nuitka to compile Python to a binary (fragile, platform-specific bugs, large binaries). Each approach has serious tradeoffs. Many Tauri + Python projects stall at the distribution stage.

**Why it happens:**
Developers defer packaging concerns to "later." By the time they address it, the Python backend has accumulated dependencies (numpy, sentence-transformers, etc.) that make bundling exponentially harder. Platform-specific compiled extensions (like SQLite bindings or ML libraries) break on cross-compilation.

**How to avoid:**
- Decide the packaging strategy in Phase 1 and validate it works before writing application code.
- Use PyInstaller with `--onefile` as the baseline. Test the bundled binary on a clean machine (no Python installed) early.
- Keep Python dependencies minimal. Avoid compiled extensions unless absolutely necessary.
- Use `httpx` over `requests`, `aiosqlite` over heavy ORMs, and avoid pandas/numpy unless truly needed.
- Set up CI/CD that builds platform-specific bundles (macOS, Windows, Linux) from day one.
- Consider whether an embedded Python (like PyO3 for Rust-Python interop) would be simpler than a sidecar.

**Warning signs:**
- Python dependency list exceeds 20 packages
- Any dependency requires C compilation (e.g., packages with `gcc` build steps)
- "Works in dev but crashes in packaged build" appearing late in development
- Bundle size exceeding 150MB

**Phase to address:**
Phase 1 (Foundation). Validate packaging before building features. A feature that can't ship is a feature that doesn't exist.

---

### Pitfall 7: Context Window Overflow in Long Group Conversations

**What goes wrong:**
Group conversations accumulate messages fast. With 5 personalities responding to each user message, a 10-turn conversation has 50+ messages. Each personality's API call includes conversation history plus its system prompt plus MCP context. Context windows fill up quickly, causing either truncated context (lost conversation continuity) or API errors (exceeding token limits). Responses degrade in quality as the model loses track of earlier discussion.

**Why it happens:**
Single-agent chat apps manage context simply: trim old messages. Multi-agent chat multiplies the problem because every personality's response is part of the history. Developers don't account for the N-multiplier effect on context window usage.

**How to avoid:**
- Implement a conversation summarization strategy: after every N turns, summarize the conversation and replace old messages with the summary.
- Per-personality context windows: each personality sees only messages relevant to it, not the entire group conversation. Use the relevance scores to filter.
- Separate "conversation context" (what the user and other personalities said) from "personality context" (system prompt, knowledge, MCP data). Prioritize personality context, summarize conversation context.
- Track token counts per API call and alert when approaching 80% of the model's context window.
- Design the data model to support message summarization from the start (summary messages as a distinct message type).

**Warning signs:**
- Response quality degrades noticeably after 15-20 turns
- Token usage per message increases linearly through a conversation
- API errors about context length appearing in longer sessions
- Personalities start "forgetting" earlier discussion points

**Phase to address:**
Phase 2 (AI Orchestration) for the strategy, Phase 4 (Polish) for summarization UX.

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Polling instead of WebSocket for Tauri-Python IPC | Simpler implementation | Latency, CPU waste, poor streaming UX | Never for streaming; acceptable for status checks |
| Storing conversation as JSON blobs instead of normalized tables | Fast prototyping | Can't query, search, or summarize efficiently; migration pain | MVP only, refactor before Phase 2 |
| Hardcoding model names/parameters | Faster to build | Can't adapt to new models, user can't customize | Never -- use config from day one |
| Skipping Python async (using sync requests lib) | Simpler code | Blocks entire backend during API calls, terrible multi-personality perf | Never -- async is mandatory for this use case |
| Single SQLite file for everything | Simple architecture | Large file, slow queries on big conversations, backup difficulties | Acceptable for v1, split later if needed |
| No streaming (wait for full response) | Simpler implementation | Unacceptable UX -- users stare at nothing for 5-30 seconds | Acceptable for internal testing only, never ship |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| OpenAI API | Not handling rate limits; crashing on 429 errors | Implement exponential backoff with jitter; use a request queue with configurable concurrency |
| Anthropic API | Assuming identical API shape to OpenAI; using OpenAI wrapper libraries | Use the official Anthropic Python SDK directly; handle the different streaming format (SSE vs. chunks) |
| MCP Protocol | Assuming MCP servers are always available and fast | Implement timeouts (5s for tool calls), circuit breakers, and fallback behavior when MCP is unavailable |
| SQLite from Python | Using the synchronous `sqlite3` module in async code | Use `aiosqlite` for async access; never block the event loop with synchronous DB calls |
| Tauri Sidecar | Assuming sidecar stdout is clean (no Python warnings/logs polluting JSON) | Use stderr for Python logging, stdout exclusively for structured IPC data; set `PYTHONUNBUFFERED=1` |
| Tauri IPC | Sending large payloads (full conversation history) through Tauri commands | Send references/IDs through Tauri IPC; let Python manage data and send only what the UI needs |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading all messages on conversation open | Slow app start, memory spike | Paginate conversation loading; load last 50 messages, lazy-load on scroll | >500 messages in a conversation |
| Re-rendering entire chat on each streaming token | UI jank, dropped frames, high CPU | Virtualized list; only update the actively-streaming message component | >100 messages visible, streaming active |
| No connection pooling for LLM API calls | New TCP connection per request, SSL handshake overhead | Use `httpx.AsyncClient` with connection pooling, keep-alive | >5 concurrent personality responses |
| Storing full MCP tool results in conversation history | Context window fills with tool output, high token costs | Store tool results separately; include only a summary in conversation context | Any MCP tool returning >1000 tokens |
| Embedding/indexing knowledge files synchronously | UI freezes during file upload | Process knowledge files in a background task; show progress indicator | Files >1MB or >10 files at once |
| Python sidecar memory growth | App uses 500MB+ after extended use | Restart Python sidecar periodically or after memory threshold; use memory profiling in dev | After 2+ hours of active use with many conversations |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing API keys in SQLite unencrypted | Keys extractable from database file by any process with file access | Use the OS keychain (macOS Keychain, Windows Credential Manager) via Tauri's `tauri-plugin-stronghold` or similar; never store raw keys in SQLite |
| MCP servers executing arbitrary commands without sandboxing | A malicious or buggy MCP tool definition could execute dangerous commands on the user's machine | Implement an allowlist of permitted MCP commands; run MCP servers with restricted filesystem access; show users what tools will be called before execution |
| Passing user file paths to Python without validation | Path traversal -- Python backend could read/write arbitrary files | Validate all file paths against an allowed directory; use Tauri's `fs` scope to restrict accessible paths |
| Exposing the Python HTTP backend on 0.0.0.0 | Other machines on the network can access the backend, inject requests | Bind Python server to 127.0.0.1 only; use a randomized port; consider Unix domain sockets on macOS/Linux |
| Including full system prompts in error messages | Leaks personality configuration to users (may contain sensitive instructions) | Sanitize error messages; log full details to a debug log file, show generic errors in UI |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| No indication of which personalities are "thinking" | User doesn't know if the app is working or frozen | Show typing indicators per personality with their avatar; indicate "evaluating relevance..." vs "composing response..." |
| All personalities respond at once in a wall of text | Overwhelming, impossible to read, feels like spam | Stagger responses with 500ms delays; show one at a time with smooth animation; let users collapse responses |
| No way to see WHY a personality responded or stayed silent | Users can't tune relevance; feels like a black box | Show a brief relevance reason on hover ("Responded because: mentions database design"); add a debug mode |
| Personality limit hit without warning | User is confused why a personality stopped responding mid-conversation | Show token/message budget as a progress bar on the personality card; warn at 80% |
| Identical-looking responses from similar personalities | Users can't distinguish value of different personalities | Enforce visual distinction (color coding, avatar requirements); show which knowledge/tools influenced the response |
| No way to retry or regenerate a single personality's response | User must accept bad responses or restart the conversation | Add a per-message regenerate button; allow "ask [personality] to elaborate" |

## "Looks Done But Isn't" Checklist

- [ ] **Conversation persistence:** Often missing streaming recovery -- if the app crashes mid-stream, is the partial response saved or lost? Verify by force-killing the app during streaming.
- [ ] **Personality deletion:** Often missing cascade -- deleting a personality should handle its messages in existing conversations, MCP server cleanup, and project assignments. Verify by deleting a personality with active conversations.
- [ ] **API key validation:** Often missing actual validation -- storing a key is not the same as verifying it works. Verify by entering an invalid key and checking behavior.
- [ ] **MCP tool calls:** Often missing timeout handling -- verify by configuring an MCP server that hangs indefinitely. The personality should time out and respond without the tool.
- [ ] **Multi-model support:** Often missing model-specific parameter handling -- Claude and GPT have different parameter names (max_tokens vs. max_completion_tokens), different streaming formats, different system prompt handling. Verify by switching a personality between models.
- [ ] **Conversation export:** Often missing MCP tool call results and metadata -- verify export includes tool calls, relevance scores, and personality configuration at time of response.
- [ ] **App quit:** Often missing graceful shutdown -- verify that quitting the app terminates the Python sidecar, all MCP servers, and flushes the SQLite WAL. Check for orphaned processes.
- [ ] **Error recovery:** Often missing partial failure handling -- if 1 of 5 personalities errors, do the other 4 still display? Verify by using an invalid API key for one personality only.

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Tauri-Python IPC designed wrong | HIGH | Must redesign communication layer; abstracting behind an interface helps -- replace transport without changing business logic |
| Uncontrolled parallel LLM calls | MEDIUM | Add concurrency limiter and queue; refactor orchestration to pipeline pattern; existing code can be wrapped |
| SQLite write contention | MEDIUM | Switch to WAL mode (one-line change); add write queue (moderate refactor); no data migration needed |
| Relevance evaluation too slow | LOW | Add embedding-based fast path alongside LLM evaluation; existing LLM path becomes fallback; no data model changes |
| MCP process management | MEDIUM | Build process registry and supervisor; existing MCP integration code stays, wrap with lifecycle management |
| Python packaging fails | HIGH | May require rethinking architecture (e.g., rewriting critical Python in Rust); early validation prevents this entirely |
| Context window overflow | MEDIUM | Add summarization layer; requires new message type in data model but existing messages are unaffected |

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Tauri-Python IPC Bottleneck | Phase 1: Foundation | Sidecar starts, health-checks, shuts down cleanly on a clean machine without Python installed |
| Python Packaging | Phase 1: Foundation | Packaged app runs on a machine without Python; CI builds for target platforms |
| Uncontrolled Parallel LLM Calls | Phase 2: AI Orchestration | 5+ personalities respond to a message within latency budget; API costs match expectations |
| Relevance Evaluation Latency | Phase 2: AI Orchestration | Time-to-first-response under 3 seconds with 6 active personalities |
| Context Window Overflow | Phase 2: AI Orchestration | 30-turn conversation with 5 personalities doesn't degrade response quality |
| SQLite Write Contention | Phase 1 (WAL) + Phase 2 (streaming) | No "database locked" errors with 4 personalities streaming simultaneously |
| MCP Server Lifecycle | Phase 3: MCP Integration | Kill an MCP server process; personality recovers gracefully. Quit app; no orphaned processes. |
| API Key Security | Phase 1: Foundation | API keys not findable via `strings` command on the SQLite database file |

## Sources

- Tauri sidecar documentation and community discussions on sidecar process management (training data, MEDIUM confidence)
- SQLite WAL mode documentation and concurrent access patterns (training data, HIGH confidence -- well-established)
- OpenAI and Anthropic API documentation on rate limits and streaming (training data, HIGH confidence)
- MCP specification and SDK patterns (training data, MEDIUM confidence -- protocol is relatively new)
- Multi-agent orchestration patterns from LangChain, AutoGen, CrewAI community experience (training data, MEDIUM confidence)
- Tauri + Python bundling discussions from Tauri GitHub issues and Discord (training data, MEDIUM confidence)

---
*Pitfalls research for: Multi-agent AI chat desktop app (Troop)*
*Researched: 2026-03-11*
*Note: Web search was unavailable during research. All findings based on training data. Confidence is MEDIUM overall -- patterns are well-established but specific version details and recent changes should be verified.*
