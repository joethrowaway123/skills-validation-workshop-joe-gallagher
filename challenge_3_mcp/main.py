#!/usr/bin/env python3
"""Demo runner for Challenge 3: custom MCP server + Google-provided MCP server.

Demonstrates:
1. Tool discovery over real MCP stdio from our custom Python MCP server.
2. Root-agent routing to the custom-MCP sub-agent (math / conversions).
3. Root-agent routing to Google's existing Developer Knowledge MCP sub-agent
   (grounded documentation answers).
4. Live MCP tool discovery for both servers.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Vertex AI environment (same convention as Challenges 1 and 2).
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool import McpToolset
from google.genai import types

# CHALLENGE_DIR is at sys.path[0], so bare imports work from any cwd.
from agents.custom_mcp_agent import create_custom_mcp_toolset
from agents.google_knowledge_agent import create_google_knowledge_agent
from agents.root_agent import create_root_agent

APP_NAME = "challenge_3_mcp"
USER_ID = "joe_gallagher"
SESSION_ID = "session_challenge3_demo"


def print_banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def close_mcp_toolsets(agent) -> None:
    """Gracefully shut down every McpToolset subprocess used by the agent tree."""
    stack = [agent]
    seen = set()
    while stack:
        current = stack.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        stack.extend(getattr(current, "sub_agents", None) or [])
        for tool in getattr(current, "tools", None) or []:
            if isinstance(tool, McpToolset):
                await tool.close()


async def list_custom_tools() -> None:
    """Connects to the custom MCP server and prints its discovered tool schemas."""
    print_banner("CUSTOM MCP SERVER -- TOOL DISCOVERY (no LLM involved)")
    toolset = create_custom_mcp_toolset()
    try:
        tools = await toolset.get_tools()
        print(f"Connected over stdio. Discovered {len(tools)} tools:\n")
        for tool in tools:
            print(f"  • {tool.name}: {tool.description}")
    finally:
        await toolset.close()
    print("\n✅ Custom Python functions are exposed as real MCP tools.")


async def list_google_tools() -> None:
    """Connects to Google's MCP server and prints its discovered tools."""
    print_banner("GOOGLE-PROVIDED MCP SERVER -- TOOL DISCOVERY")
    toolset = create_google_knowledge_agent().tools[0]
    try:
        tools = await toolset.get_tools()
        print(f"Discovered {len(tools)} tools from Google's Developer Knowledge MCP server:\n")
        for tool in tools:
            print(f"  • {tool.name}: {(tool.description or '')[:180]}")
    finally:
        await toolset.close()


async def send_message_and_stream(
    runner: Runner,
    user_msg: str,
    user_id: str,
    session_id: str,
) -> None:
    """Streams one turn, printing handoffs, MCP tool calls and the final answer."""
    print(f"\n👤 [User]: {user_msg}\n")
    content = types.Content(role="user", parts=[types.Part(text=user_msg)])

    last_author = None
    async for event in runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        if event.author != last_author:
            last_author = event.author
            print(f"🤖 [Active Agent]: {event.author}")

        if event.actions and event.actions.transfer_to_agent:
            print(f"   ↳ 🔀 [Handoff] -> '{event.actions.transfer_to_agent}'")

        # Tool calls / responses arrive as their own events -- print them live.
        for part in (event.content.parts if event.content else []) or []:
            if getattr(part, "function_call", None):
                fc = part.function_call
                print(f"   ⚙️ [MCP Tool Call] {fc.name}({fc.args})")
            if getattr(part, "function_response", None):
                fr = part.function_response
                print(f"   📥 [MCP Tool Result] {str(fr.response)[:400]}")

        if event.is_final_response() and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    print(f"\n💬 [{event.author}]:\n{part.text.strip()}\n")


async def run_automated_showcase() -> None:
    print_banner("CHALLENGE 3: CUSTOM MCP + GOOGLE MCP ROUTING")
    print("Building root agent and both MCP-backed sub-agents...")

    # Verify the custom MCP server directly first (deterministic, no LLM).
    await list_custom_tools()

    root = create_root_agent()
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )
    runner = Runner(
        agent=root,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # ---- Turn 1: custom MCP math -------------------------------------------
    print_banner("TURN 1: ROUTING TO THE CUSTOM MCP SUB-AGENT (ARITHMETIC)")
    await send_message_and_stream(
        runner,
        "Use the custom MCP calculator tools. What is (128 * 24) + 57? "
        "Also tell me the result of 2 ** 10.",
        USER_ID,
        SESSION_ID,
    )

    # ---- Turn 2: custom MCP conversions ------------------------------------
    print_banner("TURN 2: ROUTING TO THE CUSTOM MCP SUB-AGENT (CONVERSIONS)")
    await send_message_and_stream(
        runner,
        "Using your custom MCP tools, convert 37 degrees Celsius to Fahrenheit, "
        "42 kilometers to miles, and count the words in 'MCP tools make agents "
        "much more capable'.",
        USER_ID,
        SESSION_ID,
    )

    # ---- Turn 3: Google-provided MCP server --------------------------------
    print_banner("TURN 3: ROUTING TO THE GOOGLE-PROVIDED MCP SUB-AGENT")
    await send_message_and_stream(
        runner,
        "Using Google's official developer documentation MCP server, what is the "
        "recommended way to list Cloud Storage buckets in Python? Keep it short.",
        USER_ID,
        SESSION_ID,
    )

    # ---- Turn 4: routing explanation ---------------------------------------
    print_banner("TURN 4: ROUTER EXPLAINS THE TWO MCP SERVERS")
    await send_message_and_stream(
        runner,
        "Which MCP server would handle 'what is 19 * 73', and which would handle "
        "'how do I use Cloud Run with ADK'? Answer in one short sentence.",
        USER_ID,
        SESSION_ID,
    )

    print_banner("SESSION STATE INSPECTION")
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )
    print(f"State keys: {list(session.state.keys())}")

    await close_mcp_toolsets(root)
    print_banner("DEMONSTRATION COMPLETE")


async def run_interactive_mode() -> None:
    print_banner("CHALLENGE 3: INTERACTIVE MCP PLAYGROUND")
    print("Ask for math/conversions (custom MCP) or Google developer docs/APIs (Google MCP).")
    print("Type 'exit', 'quit', or 'q' to end the session.\n")

    root = create_root_agent()
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )
    runner = Runner(
        agent=root,
        app_name=APP_NAME,
        session_service=session_service,
    )

    try:
        while True:
            try:
                user_input = input("\n👤 [User]: ").strip()
            except (KeyboardInterrupt, EOFError):
                break
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                break
            await send_message_and_stream(runner, user_input, USER_ID, SESSION_ID)
    finally:
        await close_mcp_toolsets(root)
        print("\nExiting. MCP subprocesses closed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Challenge 3: custom MCP server + Google-provided MCP server"
    )
    parser.add_argument("--interactive", action="store_true", help="Interactive chat mode")
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="Discover custom MCP tools over stdio without calling an LLM",
    )
    parser.add_argument(
        "--list-google-tools",
        action="store_true",
        help="Discover tools from Google's Developer Knowledge MCP server",
    )
    args = parser.parse_args()

    if args.list_tools:
        asyncio.run(list_custom_tools())
    elif args.list_google_tools:
        asyncio.run(list_google_tools())
    elif args.interactive:
        asyncio.run(run_interactive_mode())
    else:
        asyncio.run(run_automated_showcase())


if __name__ == "__main__":
    main()
