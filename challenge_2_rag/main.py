#!/usr/bin/env python3
"""Main runner for Challenge 2: Enterprise RAG Agent with Vertex AI RAG Engine & Google Search.

Demonstrates:
1. Live Google Cloud Vertex AI RAG Engine corpus + GCS document bucket.
2. Root router routing private enterprise queries to `doc_search_agent` (VertexAiRagRetrieval).
3. Root router routing public web queries to `basic_search_agent` (google_search).
4. Hybrid synthesis combining private RAG citations with live Google Search results.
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

# Add challenge_2_rag dir to sys.path
CHALLENGE_DIR = Path(__file__).resolve().parent
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.rag_agent import create_rag_agent
from tools.gcs_utils import (
    get_default_bucket_name,
    get_unique_local_documents,
    upload_docs_to_gcs_bucket,
)
from tools.rag_engine_store import resolve_rag_corpus_name

APP_NAME = "challenge_2_rag"
USER_ID = "joe_gallagher"
SESSION_ID = "session_challenge2_demo"


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def send_message_and_stream(runner: Runner, user_msg: str, user_id: str, session_id: str):
    """Sends a message to the ADK runner and streams tool routing and responses."""
    print(f"\n👤 [User]: {user_msg}\n")
    content = types.Content(role="user", parts=[types.Part(text=user_msg)])

    last_author = None
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.author != last_author:
            last_author = event.author
            print(f"🤖 [Active Agent]: {event.author}")

        if event.actions and event.actions.transfer_to_agent:
            print(f"   ↳ 🔀 [Handoff]: Transferring to '{event.actions.transfer_to_agent}'")

        if event.content and event.content.parts:
            for part in event.content.parts:
                if getattr(part, "function_call", None):
                    print(f"   ⚙️ [Tool Route]: {part.function_call.name}({part.function_call.args})")
                elif getattr(part, "text", None) and event.is_final_response():
                    print(f"\n💬 [{event.author} Grounded Response]:\n{part.text.strip()}\n")


async def run_automated_showcase():
    """Runs an end-to-end automated demonstration of Challenge 2 routing."""
    print_banner("CHALLENGE 2: VERTEX AI RAG ENGINE + GOOGLE SEARCH ROUTER")
    corpus_name = resolve_rag_corpus_name()
    bucket_name = get_default_bucket_name()
    unique_docs = get_unique_local_documents()

    print(f"☁️  Vertex AI RAG Corpus : {corpus_name}")
    print(f"🪣  GCS Docs Bucket      : gs://{bucket_name}/docs/")
    print(f"📚  Corporate Documents  : {len(unique_docs)} indexed documents")
    for doc in unique_docs:
        print(f"   • [{doc['id']}] {doc['title']} ({doc['category']})")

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

    # TURN 1: Private Vertex AI RAG Query
    print_banner("DEMO QUERY 1: Private Enterprise RAG (Parental Leave & MFA Policy)")
    await send_message_and_stream(
        runner,
        user_msg=(
            "What are NovaCorp's policies for parental leave duration and mandatory MFA "
            "authentication? Cite the document IDs and sections."
        ),
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # TURN 2: Public Live Google Search Query
    print_banner("DEMO QUERY 2: Live Google Search (External Web Query)")
    await send_message_and_stream(
        runner,
        user_msg="Search the web for what FIDO2 WebAuthn hardware security keys are and name two common vendors.",
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # TURN 3: Hybrid Private RAG + Live Google Search Query
    print_banner("DEMO QUERY 3: Hybrid Query (Internal Allowance + Live Market Pricing)")
    await send_message_and_stream(
        runner,
        user_msg=(
            "First, check NovaCorp's annual home office equipment allowance in POL-2026-V3. "
            "Then use Google Search to find the current price range of an ergonomic standing desk "
            "to see if the allowance covers it."
        ),
        user_id=USER_ID,
        session_id=SESSION_ID,
    )

    # Session State Inspection
    print_banner("SESSION STATE INSPECTION")
    session = await session_service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
    print(f"Session State Keys: {list(session.state.keys())}")
    for k, v in session.state.items():
        print(f"  • {k}: {v}")

    print_banner("DEMONSTRATION COMPLETE — PRIVATE RAG + GOOGLE SEARCH VERIFIED")


async def run_interactive_mode():
    """Runs an interactive chat loop with the RAG coordinator."""
    print_banner("CHALLENGE 2: INTERACTIVE RAG + GOOGLE SEARCH CLI")
    print(f"Vertex AI RAG Corpus: {resolve_rag_corpus_name()}")
    print("Ask about NovaCorp policies, IT security, cloud architecture, SLAs, or live web topics.")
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
    parser = argparse.ArgumentParser(description="Challenge 2: Enterprise RAG + Google Search Runner")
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
