"""Challenge 3: custom Python MCP server + Google's existing MCP server."""

try:
    from .agents.root_agent import create_root_agent
except (ImportError, ValueError):
    from agents.root_agent import create_root_agent

root_agent = create_root_agent()
agent = root_agent

__all__ = ["create_root_agent", "root_agent", "agent"]
