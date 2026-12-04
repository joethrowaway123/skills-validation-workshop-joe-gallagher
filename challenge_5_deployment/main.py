#!/usr/bin/env python3
"""Demo CLI runner for Challenge 5: Workout Coach.

Demonstrates the standalone ADK agent with Runner + InMemorySessionService:
1. A short automated showcase of workout-planning requests.
2. Interactive terminal chat (``--interactive``).
3. Offline inspection of the system instruction (``--show-instruction``).
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for _p in (str(REPO_ROOT), str(CHALLENGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

try:
    from .agent import WORKOUT_COACH_INSTRUCTION, create_workout_coach_agent
except ImportError:
    from agent import WORKOUT_COACH_INSTRUCTION, create_workout_coach_agent

APP_NAME = "challenge_5_deployment"
USER_ID = "joe_gallagher"
SESSION_ID = "session_workout_demo"


def print_banner(title: str) -> None:
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def run_single_turn(
    runner: Runner, user_msg: str, session_id: str
) -> str:
    """Sends one message to the agent and collects the final text response."""
    content = types.Content(role="user", parts=[types.Part(text=user_msg)])
    final_parts: list[str] = []
    async for event in runner.run_async(
        user_id=USER_ID, session_id=session_id, new_message=content
    ):
        if event.is_final_response() and event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "text", None):
                    final_parts.append(part.text.strip())
    return "\n".join(final_parts)


async def run_automated_showcase() -> None:
    print_banner("CHALLENGE 5: WORKOUT COACH (STANDALONE ADK APP)")
    print("Creating an InMemorySessionService and running three sample coaching turns.")

    agent = create_workout_coach_agent()
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )
    runner = Runner(
        agent=agent, app_name=APP_NAME, session_service=session_service
    )

    sample_prompts = [
        (
            "Beginner, 3 days a week, no equipment",
            "I'm a beginner who wants to get stronger. I can train 3 days a week "
            "for 45 minutes and I have no equipment at home. Can you build me a plan?",
        ),
        (
            "Intermediate, 4 days a week, gym available",
            "I've been lifting for a year. I want to gain muscle, can train 4 days a "
            "week, and have a full gym. Give me a weekly split.",
        ),
        (
            "Refinement with an injury constraint",
            "My shoulder hurts sometimes during overhead presses. Can you adjust "
            "the plan and suggest alternatives?",
        ),
    ]

    for idx, (label, prompt) in enumerate(sample_prompts, start=1):
        print_banner(f"TURN {idx}: {label}")
        print(f"\n[Athlete]: {prompt}\n")
        reply = await run_single_turn(runner, prompt, SESSION_ID)
        print(f"\n[Coach Nova]:\n{reply}\n")

    print_banner("SHOWCASE COMPLETE")


async def run_interactive_mode() -> None:
    print_banner("CHALLENGE 5: INTERACTIVE WORKOUT COACH")
    print("Tell the coach your goal, experience, schedule, and equipment.")
    print("Type 'exit', 'quit', or 'q' to stop.\n")

    agent = create_workout_coach_agent()
    session_service = InMemorySessionService()
    session_id = "interactive_workout"
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=session_id
    )
    runner = Runner(
        agent=agent, app_name=APP_NAME, session_service=session_service
    )

    while True:
        try:
            user_input = input("\n[Athlete]: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit", "q"):
            break

        reply = await run_single_turn(runner, user_input, session_id)
        print(f"\n[Coach Nova]:\n{reply}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Challenge 5: Workout Coach (standalone ADK app)"
    )
    parser.add_argument(
        "--interactive", action="store_true", help="Interactive terminal chat"
    )
    parser.add_argument(
        "--show-instruction",
        action="store_true",
        help="Print the system instruction without calling the LLM",
    )
    args = parser.parse_args()

    if args.show_instruction:
        print_banner("WORKOUT COACH SYSTEM INSTRUCTION")
        print(WORKOUT_COACH_INSTRUCTION)
    elif args.interactive:
        asyncio.run(run_interactive_mode())
    else:
        asyncio.run(run_automated_showcase())


if __name__ == "__main__":
    main()
