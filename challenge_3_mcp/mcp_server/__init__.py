"""Custom MCP server package for Challenge 3.

The server itself lives in ``server.py`` so it can be launched as a standalone
stdio subprocess by ADK's ``McpToolset``.
"""

from .server import TOOL_NAMES, server

__all__ = ["TOOL_NAMES", "server"]
