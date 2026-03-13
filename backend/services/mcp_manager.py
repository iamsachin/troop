"""MCP client session lifecycle management."""

from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class McpManager:
    """Manages MCP client sessions with lazy initialization."""

    def __init__(self):
        self._sessions: dict[str, ClientSession] = {}
        self._exit_stacks: dict[str, AsyncExitStack] = {}

    def _cache_key(self, personality_id: str, config: dict) -> str:
        """Build a cache key from personality_id and config id."""
        return f"{personality_id}:{config.get('id', config.get('name', ''))}"

    async def get_session(self, personality_id: str, config: dict) -> ClientSession:
        """Get or create an MCP client session for a personality config.

        Lazily initializes the session on first access.
        """
        key = self._cache_key(personality_id, config)
        if key in self._sessions:
            return self._sessions[key]

        exit_stack = AsyncExitStack()
        await exit_stack.__aenter__()

        params = StdioServerParameters(
            command=config["command"],
            args=config.get("args", []),
            env=config.get("env") or None,
        )

        stdio_transport = await exit_stack.enter_async_context(stdio_client(params))
        read_stream, write_stream = stdio_transport
        session = await exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await session.initialize()

        self._sessions[key] = session
        self._exit_stacks[key] = exit_stack
        return session

    async def get_tools(self, personality_id: str, config: dict) -> list:
        """Get available tools from an MCP server."""
        session = await self.get_session(personality_id, config)
        result = await session.list_tools()
        return result.tools

    async def call_tool(
        self, personality_id: str, config: dict, tool_name: str, arguments: dict
    ) -> str:
        """Call a tool on an MCP server and return the result as string."""
        session = await self.get_session(personality_id, config)
        result = await session.call_tool(tool_name, arguments)
        # Extract text content from result
        if result.content:
            return "\n".join(
                getattr(c, "text", str(c)) for c in result.content
            )
        return ""

    async def close_session(self, personality_id: str) -> None:
        """Close all sessions for a personality."""
        keys_to_remove = [k for k in self._sessions if k.startswith(f"{personality_id}:")]
        for key in keys_to_remove:
            if key in self._exit_stacks:
                try:
                    await self._exit_stacks[key].__aexit__(None, None, None)
                except Exception:
                    pass
                del self._exit_stacks[key]
            if key in self._sessions:
                del self._sessions[key]

    async def close_all(self) -> None:
        """Close all active sessions."""
        for key in list(self._exit_stacks.keys()):
            try:
                await self._exit_stacks[key].__aexit__(None, None, None)
            except Exception:
                pass
        self._sessions.clear()
        self._exit_stacks.clear()


# Module-level singleton
mcp_manager = McpManager()


# ---------------------------------------------------------------------------
# Tool format conversion helpers
# ---------------------------------------------------------------------------


def mcp_tools_to_anthropic(tools: list) -> list[dict]:
    """Convert MCP tool objects to Anthropic tool format."""
    return [
        {
            "name": t.name,
            "description": t.description or "",
            "input_schema": t.inputSchema,
        }
        for t in tools
    ]


def mcp_tools_to_openai(tools: list) -> list[dict]:
    """Convert MCP tool objects to OpenAI function format."""
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": t.inputSchema,
            },
        }
        for t in tools
    ]
