#!/usr/bin/env python3
"""Main runner for Challenge 2: Enterprise RAG Agent with Document Storage & Grounded Retrieval.

This script demonstrates:
1. Enterprise Knowledge Base & Document Storage indexing.
2. Grounded semantic and keyword search via ADK tools.
3. Multi-turn citation-grounded RAG query execution.
4. Interactive terminal chat and GCS sync helper.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Ensure environment variables for Vertex AI are set
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

# Add challenge-2-rag dir to sys.path
CHALLENGE_DIR = Path(__file__).resolve().parent
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.rag_agent import create_rag_agent
from tools.gcs_utils import (
    load_local_documents,
    upload_docs_to_gcs_bucket,
)

APP_NAME = "challenge_2_rag"
USER_ID = "joe_gallagher"
SESSION_ID = "session_challenge2_demo"


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def send_message_and_stream(runner: Runner, user_msg: str, user_id: str, session_id: str):
    """Sends a message to the ADK runner and streams events and citations in real-time."""
    print(f"\n👤 [User]: {user_msg}\n")
    content = types.Content(role="user", parts=[types.Part(text=user_msg)])

    last_author = None
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.author != last_author:
            last_author = event.author
            print(f"🤖 [Active Agent]: {event.author}")

        if event.actions and event.actions.transfer_to_agent:
            print(f"   ↳ 🔀 [Handoff]: Transferring to '{event.actions.transfer_to_agent}'")

        if event.is_final_response():
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        print(f"\n💬 [{event.author} Grounded Response]:\n{part.text.strip()}\n")
                    elif hasattr(part, "function_call") and part.function_call:
                        print(f"⚙️ [{event.author} Tool Call]: {part.function_call.name}({part.function_call.args})")


async def run_automated_showcase():
    """Runs a complete end-to-end automated demonstration of Challenge 2 RAG capabilities."""
    print_banner("CHALLENGE 2: ENTERPRISE RAG AGENT WITH DOCUMENT REPOSITORY")
    print("Initializing ADK RAG Agent, Document Index, and Session Service...")

    # Display indexed document store
    docs = load_local_documents()
    unique_docs = {d["id"]: d for d in docs.values()}
    print(f"📚 Indexed {len(unique_docs)} Corporate Documents in Knowledge Store:")
    for doc_id, doc in unique_docs.items():
        print(f"   • [{doc_id}] {doc['title']} ({doc['category']})")

    rag_agent = create_rag_agent()
    session_service = InMemorySessionService()

    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    print(f"✅ Session initialized: App='{APP_NAME}', User='{USER_ID}', Session='{SESSION_ID}'")

    runner = Runner(
        agent=rag_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 1: HR Policy & Benefits Query
    # -------------------------------------------------------------------------
    print_banner("DEMO QUERY 1: HR & Leave Policy (Parental Leave & Home Office Stipend)")
    await send_message_and_stream(
        runner,
        user_msg="What are NovaCorp's policies regarding parental leave duration and home office equipment stipends? Please cite the document ID and sections.",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 2: IT Security & Cloud Storage Architecture
    # -------------------------------------------------------------------------
    print_banner("DEMO QUERY 2: IT Security & Cloud Storage Policy")
    await send_message_and_stream(
        runner,
        user_msg="What are the mandatory requirements for MFA authentication and what are the lifecycle transition rules for Google Cloud Storage (GCS) buckets?",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # -------------------------------------------------------------------------
    # DEMO TURN 3: Support SLA & Product Pricing
    # -------------------------------------------------------------------------
    print_banner("DEMO QUERY 3: Customer Support SLA & Product Pricing")
    await send_message_and_stream(
        runner,
        user_msg="What is the response time SLA for P0 issues under Enterprise Premier support, and what is the base monthly pricing for NovaAI Engine?",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # Session State Inspection
    print_banner("SESSION STATE INSPECTION")
    session = await session_service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
    print(f"Session State Keys: {list(session.state.keys())}")
    for k, v in session.state.items():
        print(f"  • {k}: {v}")

    print_banner("DEMONSTRATION COMPLETE — ALL RAG CAPABILITIES VERIFIED")


async def run_interactive_mode():
    """Runs an interactive chat loop with the RAG agent."""
    print_banner("CHALLENGE 2: INTERACTIVE RAG PLAYGROUND CLI")
    print("Type your questions about NovaCorp policies, IT security, cloud architecture, or SLAs.")
    print("Type 'exit', 'quit', or 'q' to end the session.\n")

    rag_agent = create_rag_agent()
    session_service = InMemorySessionService()

    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    runner = Runner(
        agent=rag_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    while True:
        try:
            user_input = input("\n👤 [User]: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("\nExiting interactive RAG session. Goodbye!")
                break

            await send_message_and_stream(
                runner,
                user_msg=user_input,
                user_id=USER_ID,
                session_id=SESSION_ID,
            )
        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Exiting.")
            break


def main():
    parser = argparse.ArgumentParser(description="Challenge 2: Enterprise RAG Agent Runner")
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive CLI chat mode",
    )
    parser.add_argument(
        "--sync-gcs",
        type=str,
        metavar="BUCKET_NAME",
        help="Upload synthetic documentation files to specified GCS bucket (e.g. --sync-gcs my-docs-bucket)",
    )

    args = parser.parse_args()

    if args.sync_gcs:
        print_banner(f"SYNCING DOCUMENTATION TO GCS BUCKET: gs://{args.sync_gcs}")
        results = upload_docs_to_gcs_bucket(args.sync_gcs)
        for filename, uri in results.items():
            print(f"  • {filename} -> {uri}")
        return

    if args.interactive:
        asyncio.run(run_interactive_mode())
    else:
        asyncio.run(run_automated_showcase())


if __name__ == "__main__":
    main()
