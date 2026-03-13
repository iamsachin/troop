# Troop

A desktop app for orchestrating conversations with multiple AI personalities simultaneously. Chat with a team of AI agents — each with its own model, system prompt, knowledge base, and tools — all in one window.

Built with Tauri 2, Vue 3, and a Python FastAPI backend.

## Features

- **Multi-agent chat** — multiple AI personalities respond in parallel with streaming output
- **@mentions** — direct messages to specific personalities or let relevance filtering decide who responds
- **Personality customization** — configure name, avatar, model (OpenAI/Anthropic), system prompt, talkativeness, and sensitivity per agent
- **Projects** — organize personalities and conversations into workspaces
- **Knowledge attachments** — attach files, URLs, or text snippets to a personality for context injection
- **MCP tool use** — connect Model Context Protocol servers to personalities for tool access (web search, code execution, etc.)
- **URL preprocessing** — links in messages are automatically crawled and previewed
- **Usage tracking** — monitor token and message usage per personality per conversation
- **Secure key storage** — API keys stored in the system keyring

## Prerequisites

- [Node.js](https://nodejs.org/) (v18+)
- [Rust](https://www.rust-lang.org/tools/install) (for Tauri)
- [Python 3.11+](https://www.python.org/)
- API keys for [OpenAI](https://platform.openai.com/api-keys) and/or [Anthropic](https://console.anthropic.com/)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/iamsachin/troop.git
cd troop
```

### 2. Install frontend dependencies

```bash
npm install
```

### 3. Set up the Python backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

### 4. Run in development mode

```bash
./dev.sh
```

This starts both the Python backend (port 8765) and the Tauri dev server (port 1420).

Or run them separately:

```bash
# Terminal 1 — backend
backend/.venv/bin/python backend/main.py

# Terminal 2 — frontend + Tauri
npx tauri dev
```

### 5. Configure API keys

Once the app launches, go to **Settings** and enter your OpenAI and/or Anthropic API keys.

## Usage

1. **Create a project** — projects group your personalities and conversations
2. **Add personalities** — give each one a name, model, and system prompt
3. **Start chatting** — send a message and all enabled personalities respond
4. **Use @mentions** — type `@PersonalityName` to direct a message to a specific agent
5. **Attach knowledge** — edit a personality and add files/URLs/text in the Knowledge tab
6. **Add MCP servers** — configure tool servers in the MCP tab for tool-using agents

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Desktop | Tauri 2 (Rust) |
| Frontend | Vue 3, TypeScript, Tailwind CSS, shadcn-vue |
| Backend | FastAPI, SQLite (aiosqlite), SSE streaming |
| AI | OpenAI API, Anthropic API, MCP |

## Building for Production

```bash
npx tauri build
```

The built app will be in `src-tauri/target/release/bundle/`.

## License

MIT
