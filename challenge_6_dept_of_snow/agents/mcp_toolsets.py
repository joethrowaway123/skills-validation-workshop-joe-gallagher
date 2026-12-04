"""Shared ADK McpToolset factories for ADS Backend and Maps/OSRM MCP servers."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Iterable, Optional

from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

MCP_DIR = Path(__file__).resolve().parent.parent / "mcp_servers"
ADS_BACKEND_SERVER_PATH = MCP_DIR / "ads_backend_server.py"
MAPS_SERVER_PATH = MCP_DIR / "maps_server.py"

ADS_BACKEND_TOOLS = [
    "list_plow_fleet",
    "dispatch_plow",
    "get_road_status",
    "update_road_status",
    "list_public_alerts",
    "publish_public_alert",
]

MAPS_ROUTING_TOOLS = [
    "geocode_alaska_location",
    "get_driving_route",
    "find_detour_route",
]


def _subprocess_env() -> dict[str, str]:
    """Passes current environment explicitly so stdio MCP servers see custom env vars."""
    return dict(os.environ)


def create_ads_backend_toolset(
    tool_filter: Optional[Iterable[str]] = None,
) -> McpToolset:
    """Creates an McpToolset connected to the ADS Backend Systems stdio MCP server."""
    selected = list(tool_filter) if tool_filter is not None else list(ADS_BACKEND_TOOLS)
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=[str(ADS_BACKEND_SERVER_PATH)],
                env=_subprocess_env(),
            ),
            timeout=30,
        ),
        tool_filter=selected,
    )


def create_maps_routing_toolset(
    tool_filter: Optional[Iterable[str]] = None,
) -> McpToolset:
    """Creates an McpToolset connected to the Maps & OSRM Routing stdio MCP server."""
    selected = list(tool_filter) if tool_filter is not None else list(MAPS_ROUTING_TOOLS)
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=[str(MAPS_SERVER_PATH)],
                env=_subprocess_env(),
            ),
            timeout=30,
        ),
        tool_filter=selected,
    )


async def close_mcp_toolsets(root_agent) -> None:
    """Gracefully closes every McpToolset across an ADK agent tree."""
    stack = [root_agent]
    seen: set[int] = set()
    while stack:
        current = stack.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        stack.extend(getattr(current, "sub_agents", None) or [])
        for tool in getattr(current, "tools", None) or []:
            if isinstance(tool, McpToolset):
                await tool.close()
            elif isinstance(tool, AgentTool) and getattr(tool, "agent", None) is not None:
                stack.append(tool.agent)
