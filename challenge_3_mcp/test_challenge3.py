"""Standalone automated tests for Challenge 3 (MCP servers + routing).

No LLM calls are made. The custom server is exercised both as plain Python
functions and over a real MCP stdio connection through ADK's McpToolset.
"""

import asyncio
import importlib
import os
import sys
from pathlib import Path

# Vertex AI env (set for parity with main.py; tests never call the model).
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for path in (str(CHALLENGE_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from google.adk.tools.mcp_tool import McpToolset

from agents.custom_mcp_agent import (
    CUSTOM_TOOL_NAMES,
    MCP_SERVER_PATH,
    create_custom_mcp_agent,
    create_custom_mcp_toolset,
)
from agents.google_knowledge_agent import (
    GOOGLE_MCP_TOOLS,
    GOOGLE_MCP_URL,
    adc_auth_headers,
    create_google_knowledge_agent,
)
from agents.root_agent import create_root_agent
from mcp_server.server import add, count_words, divide, power, server


def test_custom_mcp_python_functions():
    """The MCP server's Python functions produce the expected deterministic output."""
    assert add(2, 3) == "2 + 3 = 5"
    assert divide(10, 0) == "Error: division by zero is undefined."
    assert power(2, 10) == "2 ** 10 = 1024"
    assert "3 word(s)" in count_words("MCP tools work")


def test_custom_mcp_server_registers_tools():
    """All eight functions are registered as MCP tools on the server object."""
    tools = asyncio.run(server.list_tools())
    assert sorted(tool.name for tool in tools) == sorted(CUSTOM_TOOL_NAMES)
    assert len(tools) == 8


def test_custom_mcp_toolset_discovery_over_stdio():
    """ADK's McpToolset launches our server and discovers its tools over stdio."""
    assert MCP_SERVER_PATH.exists(), MCP_SERVER_PATH

    toolset = create_custom_mcp_toolset()
    assert isinstance(toolset, McpToolset)
    params = toolset.connection_params.server_params
    assert params.command == sys.executable
    assert str(MCP_SERVER_PATH) in params.args

    async def discover_and_close():
        try:
            tools = await toolset.get_tools()
            assert sorted(tool.name for tool in tools) == sorted(CUSTOM_TOOL_NAMES)
        finally:
            await toolset.close()

    # Same event loop for connect + close so the stdio subprocess is cleaned up.
    asyncio.run(discover_and_close())


def test_google_mcp_toolset_configuration():
    """The second sub-agent is wired to Google's existing Developer Knowledge MCP server."""
    assert GOOGLE_MCP_URL == "https://developerknowledge.googleapis.com/mcp"
    assert GOOGLE_MCP_TOOLS == ["answer_query", "search_documents", "get_documents"]

    knowledge_agent = create_google_knowledge_agent()
    assert knowledge_agent.name == "google_knowledge_agent"
    assert len(knowledge_agent.tools) == 1
    toolset = knowledge_agent.tools[0]
    assert isinstance(toolset, McpToolset)
    assert toolset.connection_params.url == GOOGLE_MCP_URL

    # Google-hosted tool calls need ADC + a quota project in the headers.
    headers = adc_auth_headers()
    assert headers["Accept"] == "application/json, text/event-stream"
    assert headers.get("Authorization", "").startswith("Bearer ")
    assert headers.get("X-Goog-User-Project") == os.getenv(
        "GOOGLE_CLOUD_QUOTA_PROJECT", os.getenv("GOOGLE_CLOUD_PROJECT", "")
    )


def test_agent_structure_and_routing():
    """Root agent routes to exactly the two MCP-backed specialists."""
    custom_agent = create_custom_mcp_agent()
    root = create_root_agent()

    assert custom_agent.name == "custom_mcp_agent"
    assert len(custom_agent.tools) == 1
    assert isinstance(custom_agent.tools[0], McpToolset)
    assert root.name == "mcp_router"
    assert [sub.name for sub in root.sub_agents] == [
        "custom_mcp_agent",
        "google_knowledge_agent",
    ]
    assert "MCP" in root.description or "MCP" in root.instruction


def test_discovery_exports():
    """`adk web` can import the package and find root_agent / agent."""
    package = importlib.import_module("challenge_3_mcp")
    agent_module = importlib.import_module("challenge_3_mcp.agent")

    assert package.root_agent.name == "mcp_router"
    assert agent_module.root_agent.name == "mcp_router"
    assert agent_module.agent is agent_module.root_agent


if __name__ == "__main__":
    test_custom_mcp_python_functions()
    print("✅ Custom MCP Python functions passed")

    test_custom_mcp_server_registers_tools()
    print("✅ MCP tool registration passed")

    test_custom_mcp_toolset_discovery_over_stdio()
    print("✅ MCP stdio tool discovery passed")

    test_google_mcp_toolset_configuration()
    print("✅ Google MCP sub-agent configuration + ADC headers passed")

    test_agent_structure_and_routing()
    print("✅ Root routing structure passed")

    test_discovery_exports()
    print("✅ ADK discovery exports passed")

    print("🎉 ALL CHALLENGE 3 TESTS PASSED!")
