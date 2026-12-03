"""Sub-agent that uses the CUSTOM Challenge 3 MCP server.

The server is launched as a local stdio subprocess by ADK's ``McpToolset``.
"""

from __future__ import annotations

import sys
from pathlib import Path

from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.adk.workflow import RetryConfig
from mcp import StdioServerParameters

MODEL_NAME = "gemini-2.5-flash"

# Absolute path so the subprocess works no matter what cwd `adk web` / main.py has.
MCP_SERVER_PATH = Path(__file__).resolve().parent.parent / "mcp_server" / "server.py"

CUSTOM_TOOL_NAMES = [
    "add",
    "subtract",
    "multiply",
    "divide",
    "power",
    "celsius_to_fahrenheit",
    "kilometers_to_miles",
    "count_words",
]


def create_custom_mcp_toolset() -> McpToolset:
    """Builds the McpToolset that launches our custom Python MCP server over stdio."""
    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=[str(MCP_SERVER_PATH)],
            ),
            timeout=30,
        ),
        # Expose only the functions we intend the LLM to call.
        tool_filter=list(CUSTOM_TOOL_NAMES),
    )


def create_custom_mcp_agent() -> Agent:
    """Creates the calculator / converter sub-agent backed by the custom MCP server."""
    return Agent(
        name="custom_mcp_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(
            max_attempts=4, initial_delay=2.0, backoff_factor=2.0
        ),
        description=(
            "Math and unit-conversion specialist. Uses the custom Python MCP "
            "server (add, subtract, multiply, divide, power, celsius_to_fahrenheit, "
            "kilometers_to_miles, count_words)."
        ),
        instruction="""
You are the Calculation & Conversion specialist for Challenge 3.

You have tools that come from a CUSTOM Model Context Protocol server written in Python.
Use them for every numeric or text-counting request:

- add(a, b), subtract(a, b), multiply(a, b), divide(a, b), power(base, exponent)
- celsius_to_fahrenheit(celsius), kilometers_to_miles(kilometers), count_words(text)

Rules:
1. NEVER do arithmetic or conversions yourself. Always call the matching MCP tool.
2. Report the tool's result verbatim; do not round or rewrite its numbers.
3. If asked what you can do, list the tools above and say they come from a custom MCP server.
4. For Google-documentation questions, say 'google_knowledge_agent' should handle them. If the user's single request also needs documentation lookup, finish your calculation and then transfer to 'google_knowledge_agent' to complete the other part.
5. Keep replies short and show the tool result clearly.
""",
        tools=[create_custom_mcp_toolset()],
    )
