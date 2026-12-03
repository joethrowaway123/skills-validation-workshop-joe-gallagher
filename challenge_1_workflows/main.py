#!/usr/bin/env python3
"""Main runner for Lab 1: Multi-Agent System with Workflow, Session State, and HITL.

This script demonstrates:
1. Root Agent Routing incoming requests to specialized sub-agents.
2. 3-Stage Workflow Pipeline: Research -> Validation -> Refinement.
3. Shared Session State passing intermediate artifacts across turns.
4. Human-in-the-Loop Review: Asking user if output is adequate and recording feedback.
"""

import argparse
import asyncio
import os
import sys

# Ensure environment variables for Vertex AI are set
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Add project root and current dir to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

try:
    from challenge_1_workflows.agents.root_agent import create_root_agent
except ImportError:
    from agents.root_agent import create_root_agent

APP_NAME = "skills_validation_challenge1"
USER_ID = "joe_gallagher"
SESSION_ID = "session_challenge1_demo"


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def send_message_and_stream(runner: Runner, user_msg: str, user_id: str, session_id: str):
    """Sends a message to the runner and prints events in real-time."""
    print(f"\n👤 [User]: {user_msg}\n")
    content = types.Content(role="user", parts=[types.Part(text=user_msg)])

    last_author = None
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        # Print routing / delegation transitions
        if event.author != last_author:
            last_author = event.author
            print(f"🤖 [Active Agent]: {event.author}")

        if event.actions and event.actions.transfer_to_agent:
            print(f"   ↳ 🔀 [Handoff]: Transferring to '{event.actions.transfer_to_agent}' (Reason: {event.actions.transfer_reason or 'Intent match'})")

        if event.is_final_response():
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        print(f"\n💬 [{event.author} Output]:\n{part.text.strip()}\n")
                    elif hasattr(part, "function_call") and part.function_call:
                        print(f"\n⚙️ [{event.author} Tool Call]: {part.function_call.name}({part.function_call.args})\n")


async def run_automated_showcase():
    """Runs a complete end-to-end automated demonstration of all Lab 1 requirements."""
    print_banner("LAB 1: MULTI-AGENT SYSTEM WITH WORKFLOW, SESSION STATE & HITL")
    print("Initializing ADK Root Coordinator, Specialized Sub-Agents, and InMemorySessionService...")

    root_agent = create_root_agent()
    session_service = InMemorySessionService()

    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print(f"✅ Session initialized: App='{APP_NAME}', User='{USER_ID}', Session='{SESSION_ID}'")

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 1: Conversational Routing to Greeting Agent
    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 1: Conversational Routing (Root -> Greeting Agent)")
    await send_message_and_stream(
        runner,
        user_msg="Hello! Can you introduce yourself and tell me what capabilities this system has?",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 2: Deep Request Routed to 3-Stage Workflow Pipeline
    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 2: Workflow Pipeline (Research -> Validation -> Refinement)")
    await send_message_and_stream(
        runner,
        user_msg="Please research the applications of quantum computing in healthcare and drug discovery.",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 3: Inspect Shared Session State
    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 3: Verification of Shared Session State")
    current_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    state = current_session.state
    print("Stored Keys in Session State:", list(state.keys()))
    for key in ["research_notes", "validation_report", "refined_output", "search_history"]:
        if key in state:
            val = str(state[key])
            preview = val[:200] + "..." if len(val) > 200 else val
            print(f"\n🔑 Key: '{key}' ({len(val)} chars)\n   Preview: {preview}")

    # -------------------------------------------------------------------------
    # DEMO TURN 4: Bonus - Human-in-the-Loop Review
    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 4: Bonus - Human-in-the-Loop Adequacy Review")
    await send_message_and_stream(
        runner,
        user_msg=(
            "Yes, the quantum computing healthcare briefing is adequate and covers all my requirements. "
            "Please record my positive evaluation!"
        ),
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # Re-verify session state after feedback
    updated_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print_banner("FINAL VERIFICATION: Session State with Human Feedback")
    print("Session State Keys:", list(updated_session.state.keys()))
    if "human_feedback" in updated_session.state:
        print("Recorded Human Feedback:", updated_session.state["human_feedback"])
    if "feedback_status" in updated_session.state:
        print("Feedback Status:", updated_session.state["feedback_status"])

    print_banner("LAB 1 DEMONSTRATION COMPLETED SUCCESSFULLY")


async def run_interactive_mode():
    """Runs an interactive conversational CLI session."""
    print_banner("LAB 1: INTERACTIVE MODE")
    print("Type your message and press Enter. Type 'exit' or 'quit' to end.\n")

    root_agent = create_root_agent()
    session_service = InMemorySessionService()

    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    while True:
        try:
            user_input = input("You > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Exiting interactive session.")
                break

            await send_message_and_stream(
                runner,
                user_msg=user_input,
                user_id=USER_ID,
                session_id=SESSION_ID,
            )

            # Check state
            curr_session = await session_service.get_session(
                app_name=APP_NAME,
                user_id=USER_ID,
                session_id=SESSION_ID,
            )
            print(f"📊 [Current Session State Keys]: {list(curr_session.state.keys())}\n")

        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Goodbye!")
            break


def main():
    parser = argparse.ArgumentParser(description="Lab 1: ADK Multi-Agent System Runner")
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="Run in interactive CLI mode instead of automated showcase",
    )
    args = parser.parse_args()

    if args.interactive:
        asyncio.run(run_interactive_mode())
    else:
        asyncio.run(run_automated_showcase())


if __name__ == "__main__":
    main()
