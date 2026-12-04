#!/usr/bin/env python3
"""CLI runner for Challenge 6: Alaska Department of Snow (ADS) Multi-Agent System.

Usage:
    python3 challenge_6_dept_of_snow/main.py --list-tools
    python3 challenge_6_dept_of_snow/main.py --prompt "Check Seward Highway Turnagain Pass status"
    python3 challenge_6_dept_of_snow/main.py --demo
    python3 challenge_6_dept_of_snow/main.py --interactive
    python3 challenge_6_dept_of_snow/main.py --show-instruction
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault("GOOGLE_GENAI_USE_ENTERPRISE", "1")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

if __package__:
    from .agent import ROOT_INSTRUCTION, create_root_agent
    from .agents.mcp_toolsets import (
        close_mcp_toolsets,
        create_ads_backend_toolset,
        create_maps_routing_toolset,
    )
    from .rag.rag_store import list_ads_policies
else:
    from agent import ROOT_INSTRUCTION, create_root_agent
    from agents.mcp_toolsets import (
        close_mcp_toolsets,
        create_ads_backend_toolset,
        create_maps_routing_toolset,
    )
    from rag.rag_store import list_ads_policies

APP_NAME = "challenge_6_dept_of_snow"
USER_ID = "ads_operator"
DEFAULT_SESSION_ID = "ads_storm_session"


async def list_all_tools() -> None:
    """Discovers tools from both MCP servers over stdio and lists ADS RAG policies."""
    print("=== 1. ADS Backend Systems MCP Server (stdio) ===")
    backend_ts = create_ads_backend_toolset()
    try:
        tools = await backend_ts.get_tools()
        print(f"Discovered {len(tools)} tools:")
        for t in tools:
            first_line = (t.description or "").strip().splitlines()[0]
            print(f"  - {t.name}: {first_line}")
    finally:
        await backend_ts.close()

    print("\n=== 2. Maps & OSRM Routing MCP Server (stdio) ===")
    maps_ts = create_maps_routing_toolset()
    try:
        tools = await maps_ts.get_tools()
        print(f"Discovered {len(tools)} tools:")
        for t in tools:
            first_line = (t.description or "").strip().splitlines()[0]
            print(f"  - {t.name}: {first_line}")
    finally:
        await maps_ts.close()

    print("\n=== 3. ADS Policy RAG Catalog ===")
    print(list_ads_policies())


async def run_turn(
    runner: Runner,
    user_message: str,
    session_id: str,
    verbose: bool = True,
) -> str:
    """Sends a single operator message through the ADK Runner and returns the reply."""
    content = types.Content(
        role="user",
        parts=[types.Part.from_text(text=user_message)],
    )
    final_parts: list[str] = []
    last_author = None

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=content,
    ):
        if verbose and event.author != last_author:
            last_author = event.author
            print(f"\n[Agent: {event.author}]")

        if verbose and event.actions and event.actions.transfer_to_agent:
            print(f"  -> Handoff to '{event.actions.transfer_to_agent}'")

        if verbose and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "function_call", None):
                    fc = part.function_call
                    print(f"  [Tool Call] {fc.name}({fc.args})")

        if event.is_final_response() and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    final_parts.append(part.text.strip())

    return "\n".join(final_parts)


async def run_single_prompt(prompt: str) -> None:
    root = create_root_agent()
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=DEFAULT_SESSION_ID,
    )
    runner = Runner(
        agent=root,
        app_name=APP_NAME,
        session_service=session_service,
    )
    try:
        reply = await run_turn(runner, prompt, DEFAULT_SESSION_ID, verbose=True)
        print(f"\n[ADS Coordinator Reply]:\n{reply}")
    finally:
        await close_mcp_toolsets(root)


async def run_demo() -> None:
    """Runs a 4-turn storm-response demo showcasing all sub-agents & grounding sources."""
    prompts = [
        (
            "Turn 1 — Road Status + Closure Policy + Detour (MCP + RAG)",
            "Check live conditions on Seward Highway Turnagain Pass. Does it meet "
            "ADS mandatory closure criteria, what approvals are needed, and is there a paved detour?",
        ),
        (
            "Turn 2 — Field Dispatch Safety Rule + OSRM Route (MCP + RAG)",
            "Can we dispatch PLOW-104 from Anchorage to Turnagain Pass right now? "
            "If not, explain why per ADS policy and check driving ETA for an eligible Southcentral plow.",
        ),
        (
            "Turn 3 — Public Communications 511 Alert Draft (MCP + RAG)",
            "Draft a compliant Alaska 511 WARNING alert for Seward Highway Turnagain Pass "
            "based on live conditions. Do not publish it yet.",
        ),
        (
            "Turn 4 — Real-Time Conditions + Governance (Google Search + RAG)",
            "What is the current weather in Anchorage, Alaska right now? Also remind me whether "
            "ADS staff are allowed to paste storm dispatch logs into consumer AI chatbots.",
        ),
    ]

    root = create_root_agent()
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id="ads_demo_session",
    )
    runner = Runner(
        agent=root,
        app_name=APP_NAME,
        session_service=session_service,
    )
    try:
        for title, prompt in prompts:
            print("\n" + "=" * 76)
            print(f" {title}")
            print("=" * 76)
            print(f"[Operator]: {prompt}")
            reply = await run_turn(runner, prompt, "ads_demo_session", verbose=True)
            print(f"\n[Response]:\n{reply}")
    finally:
        await close_mcp_toolsets(root)


async def run_interactive() -> None:
    print("Alaska Department of Snow (ADS) — Storm Response Interactive CLI")
    print("Type 'exit', 'quit', or 'q' to stop.\n")

    root = create_root_agent()
    session_service = InMemorySessionService()
    session_id = "interactive_ads_session"
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    runner = Runner(
        agent=root,
        app_name=APP_NAME,
        session_service=session_service,
    )

    try:
        while True:
            try:
                user_input = input("\n[Operator]: ").strip()
            except (KeyboardInterrupt, EOFError):
                break
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                break

            reply = await run_turn(runner, user_input, session_id, verbose=True)
            print(f"\n[ADS Assistant]:\n{reply}")
    finally:
        await close_mcp_toolsets(root)
        print("\nClosed MCP servers cleanly.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Challenge 6: Alaska Department of Snow (ADS) Multi-Agent CLI"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start an interactive operator chat session",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the 4-turn storm-response showcase",
    )
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="Discover tools from both stdio MCP servers and list ADS RAG policies (no LLM)",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default="Give me a quick overview of current Alaska highway storm conditions and which ADS policies govern closures.",
        help="Send a single prompt in non-interactive mode",
    )
    parser.add_argument(
        "--show-instruction",
        action="store_true",
        help="Print the root agent instruction without calling the LLM",
    )
    args = parser.parse_args()

    if args.show_instruction:
        print(ROOT_INSTRUCTION)
    elif args.list_tools:
        asyncio.run(list_all_tools())
    elif args.demo:
        asyncio.run(run_demo())
    elif args.interactive:
        asyncio.run(run_interactive())
    else:
        asyncio.run(run_single_prompt(args.prompt))


if __name__ == "__main__":
    main()
