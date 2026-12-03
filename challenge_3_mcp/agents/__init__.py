"""ADK sub-agents for Challenge 3 (MCP routing demo)."""

try:
    from .custom_mcp_agent import create_custom_mcp_agent, create_custom_mcp_toolset
    from .google_knowledge_agent import (
        create_google_knowledge_agent,
        create_google_knowledge_toolset,
    )
    from .root_agent import create_root_agent
except (ImportError, ValueError):
    from agents.custom_mcp_agent import create_custom_mcp_agent, create_custom_mcp_toolset
    from agents.google_knowledge_agent import (
        create_google_knowledge_agent,
        create_google_knowledge_toolset,
    )
    from agents.root_agent import create_root_agent

__all__ = [
    "create_custom_mcp_agent",
    "create_custom_mcp_toolset",
    "create_google_knowledge_agent",
    "create_google_knowledge_toolset",
    "create_root_agent",
]
