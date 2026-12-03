#!/usr/bin/env python3
"""Custom Model Context Protocol server for Challenge 3.

This is a real, standalone MCP server built with the official MCP Python SDK.
It exposes a set of ordinary Python functions as callable MCP tools over stdio:

    add, subtract, multiply, divide, power,
    celsius_to_fahrenheit, kilometers_to_miles, count_words

ADK connects to it with ``McpToolset`` + ``StdioConnectionParams``.  The module
is intentionally self-contained (only the MCP SDK and the standard library) so
it can be launched by ``python3 /path/to/server.py`` from any working directory.

The import shim supports both MCP SDK generations:
  * v2: ``mcp.server.mcpserver.MCPServer``
  * v1: ``mcp.server.fastmcp.FastMCP``
"""

from __future__ import annotations

try:  # MCP SDK v2 (FastMCP was renamed to MCPServer)
    from mcp.server.mcpserver import MCPServer as _McpServer
except ImportError:  # pragma: no cover - fallback for MCP SDK v1
    from mcp.server.fastmcp import FastMCP as _McpServer

SERVER_NAME = "challenge3_custom_mcp"

TOOL_NAMES = [
    "add",
    "subtract",
    "multiply",
    "divide",
    "power",
    "celsius_to_fahrenheit",
    "kilometers_to_miles",
    "count_words",
]

server = _McpServer(SERVER_NAME)


@server.tool()
def add(a: float, b: float) -> str:
    """Add two numbers and return the full equation with the result."""
    return f"{a} + {b} = {a + b}"


@server.tool()
def subtract(a: float, b: float) -> str:
    """Subtract b from a and return the full equation with the result."""
    return f"{a} - {b} = {a - b}"


@server.tool()
def multiply(a: float, b: float) -> str:
    """Multiply two numbers and return the full equation with the result."""
    return f"{a} * {b} = {a * b}"


@server.tool()
def divide(a: float, b: float) -> str:
    """Divide a by b. Reports a clear error instead of crashing on division by zero."""
    if b == 0:
        return "Error: division by zero is undefined."
    return f"{a} / {b} = {a / b}"


@server.tool()
def power(base: float, exponent: float) -> str:
    """Raise base to the power of exponent and return the equation with the result."""
    return f"{base} ** {exponent} = {base ** exponent}"


@server.tool()
def celsius_to_fahrenheit(celsius: float) -> str:
    """Convert a temperature from Celsius to Fahrenheit (rounded to 2 decimals)."""
    fahrenheit = celsius * 9 / 5 + 32
    return f"{celsius}°C = {fahrenheit:.2f}°F"


@server.tool()
def kilometers_to_miles(kilometers: float) -> str:
    """Convert a distance from kilometers to miles (rounded to 3 decimals)."""
    miles = kilometers * 0.621371
    return f"{kilometers} km = {miles:.3f} miles"


@server.tool()
def count_words(text: str) -> str:
    """Count the number of whitespace-separated words in the given text."""
    words = text.split()
    preview = text if len(text) <= 80 else text[:77] + "..."
    return f'Text: "{preview}" -> {len(words)} word(s)'


if __name__ == "__main__":
    # stdio transport is what ADK's StdioConnectionParams speaks.
    server.run(transport="stdio")
