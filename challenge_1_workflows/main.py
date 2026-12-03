#!/usr/bin/env python3
"""Demo runner for Challenge 1: The Coolness Verification Bureau.

A four-turn, copy-pasteable demonstration of every requirement:
1. Root-agent routing and explicit handoffs.
2. The 3-stage workflow: Research -> Validation -> Refinement.
3. Shared session state carrying data between agents and across turns.
4. Bonus human-in-the-loop vibe check recorded into session state.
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

APP_NAME = "coolness_verification_bureau"
USER_ID = "joe_gallagher"
SESSION_ID = "session_coolness_demo"

STATE_KEYS = [
    "slang_word",
    "search_history",
    "research_notes",
    "validation_report",
    "refined_output",
    "human_feedback",
    "feedback_status",
]


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_state(session) -> None:
    """Prints the current shared session state in a compact, readable way."""
    state = session.state
    print("\n📦 Shared Session State:")
    print(f"   Keys: {list(state.keys())}")
    for key in STATE_KEYS:
        if key in state:
            value = str(state[key])
            preview = value[:180].replace("\n", " ⏎ ")
            if len(value) > 180:
                preview += " ..."
            print(f"   • {key}: {preview}")
    print()


async def send_message_and_stream(
    runner: Runner, user_msg: str, user_id: str, session_id: str
):
    """Sends a message to the runner and prints routing / tool events live."""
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
            print(
                f"   ↳ 🔀 [Handoff]: -> '{event.actions.transfer_to_agent}' "
                f"(Reason: {event.actions.transfer_reason or 'intent match'})"
            )

        if event.is_final_response():
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        print(f"\n💬 [{event.author}]:\n{part.text.strip()}\n")
                    elif hasattr(part, "function_call") and part.function_call:
                        print(
                            f"\n⚙️ [{event.author} Tool Call]: "
                            f"{part.function_call.name}({part.function_call.args})\n"
                        )


async def run_automated_showcase():
    """Runs an end-to-end demo of routing, workflow, state, and HITL feedback."""
    print_banner("CHALLENGE 1: THE COOLNESS VERIFICATION BUREAU")
    print("Booting the Chief Vibe Officer, three specialist agents, the 3-stage")
    print("workflow, and an InMemorySessionService. No external APIs required.")

    root_agent = create_root_agent()
    session_service = InMemorySessionService()

    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print(
        f"✅ Session ready: App='{APP_NAME}', User='{USER_ID}', Session='{SESSION_ID}'"
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 1: ROUTING -> GREETING AGENT")
    await send_message_and_stream(
        runner,
        user_msg="Yo! What is this place and what can you do?",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    print_banner(
        "DEMO TURN 2: HANDOFF -> 3-STAGE WORKFLOW (RESEARCH -> VALIDATE -> REFINE)"
    )
    await send_message_and_stream(
        runner,
        user_msg="Vibe check: is 'skibidi' cool?",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 3: SHARED SESSION STATE")
    current_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print_state(current_session)

    # -------------------------------------------------------------------------
    print_banner("DEMO TURN 4: BONUS - HUMAN VIBE CHECK (HITL)")
    await send_message_and_stream(
        runner,
        user_msg=(
            "Yeah, that verdict is adequate. 10/10 would consult the Bureau again. "
            "Please record my feedback!"
        ),
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    updated_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print_banner("FINAL VERIFICATION: STATE AFTER HUMAN FEEDBACK")
    print_state(updated_session)

    print_banner("DEMO COMPLETE - ALL REQUIREMENTS DEMONSTRATED")
    print("Try the interactive mode to judge your own words:")
    print("  python3 challenge_1_workflows/main.py --interactive")


async def run_interactive_mode():
    """Runs an interactive CLI session against the same shared session state."""
    print_banner("COOLNESS VERIFICATION BUREAU - INTERACTIVE MODE")
    print("Submit a word like: Is 'rizz' cool?")
    print("Then tell the referee if the verdict was adequate.")
    print("Type 'exit' or 'quit' to end.\n")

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
                print("Exiting. Stay cool.")
                break

            await send_message_and_stream(
                runner,
                user_msg=user_input,
                user_id=USER_ID,
                session_id=SESSION_ID,
            )

            current = await session_service.get_session(
                app_name=APP_NAME,
                user_id=USER_ID,
                session_id=SESSION_ID,
            )
            print(f"📊 [State Keys]: {list(current.state.keys())}\n")

        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Stay cool!")
            break


def main():
    parser = argparse.ArgumentParser(
        description="Challenge 1: Coolness Verification Bureau ADK runner"
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Run interactive CLI mode instead of the automated showcase",
    )
    args = parser.parse_args()

    if args.interactive:
        asyncio.run(run_interactive_mode())
    else:
        asyncio.run(run_automated_showcase())


if __name__ == "__main__":
    main()
