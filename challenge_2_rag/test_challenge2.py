"""Automated test suite for Challenge 2: Enterprise RAG Agent.

Verifies:
1. Document parsing and metadata extraction from local doc repository.
2. RAG Tool functionality (search_knowledge_base, read_document, list_documents_catalog).
3. ToolContext state integration (search history, retrieved docs tracking).
4. Agent instantiation, model configuration, and sub-agent bindings.
5. End-to-end runner initialization and session lifecycle management.
"""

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
from google.adk.tools import ToolContext
from google.genai import types

from agents.rag_agent import create_rag_agent
from agents.doc_search_agent import create_doc_search_agent
from agents.doc_summarizer_agent import create_doc_summarizer_agent
from agents.basic_search_agent import create_basic_search_agent
from tools.rag_tools import (
    search_knowledge_base,
    read_document,
    list_documents_catalog,
    create_rag_data_store,
    query_rag_data_store,
    list_rag_data_stores,
)
from tools.gcs_utils import load_local_documents, parse_markdown_document
from agent import root_agent, agent


class MockToolContext:
    """Mock implementation of ToolContext for unit testing tool execution."""

    def __init__(self, initial_state=None):
        self.state = initial_state if initial_state is not None else {}


def test_document_loading_and_parsing():
    """Verifies that synthetic documents in docs/ are properly loaded and parsed."""
    print("Testing document store loading and parsing...")
    docs = load_local_documents()
    assert len(docs) > 0, "No documents were loaded from docs directory!"

    expected_docs = [
        "POL-2026-V3",
        "SEC-2026-V4",
        "ARCH-2026-V2",
        "FAQ-2026-V1",
        "PROD-2026-V1",
    ]

    for expected_id in expected_docs:
        assert expected_id in docs, f"Expected document ID '{expected_id}' not found in loaded index!"
        doc = docs[expected_id]
        assert "title" in doc and len(doc["title"]) > 0
        assert "category" in doc and len(doc["category"]) > 0
        assert "sections" in doc and len(doc["sections"]) > 0
        assert "content" in doc and len(doc["content"]) > 0

    print(f"✅ Successfully verified {len(expected_docs)} synthetic documents in knowledge store.")


def test_rag_tools_search():
    """Verifies that search_knowledge_base correctly retrieves matching sections and tracks state."""
    print("Testing search_knowledge_base tool...")
    ctx = MockToolContext()

    # Query 1: Parental leave
    result_leave = search_knowledge_base(query="parental leave duration", tool_context=ctx)
    assert "POL-2026-V3" in result_leave
    assert "12 weeks" in result_leave
    assert "search_history" in ctx.state
    assert "parental leave duration" in ctx.state["search_history"]

    # Query 2: MFA Hardware Security Keys
    result_mfa = search_knowledge_base(query="MFA hardware security keys", tool_context=ctx)
    assert "SEC-2026-V4" in result_mfa
    assert "FIDO2" in result_mfa or "Titan" in result_mfa

    # Query 3: GCS Bucket Lifecycle
    result_gcs = search_knowledge_base(query="Cloud Storage lifecycle transition Nearline", tool_context=ctx)
    assert "ARCH-2026-V2" in result_gcs
    assert "Nearline" in result_gcs

    print("✅ Successfully verified search_knowledge_base relevance and state updates.")


def test_rag_tools_read_and_catalog():
    """Verifies read_document and list_documents_catalog."""
    print("Testing read_document and list_documents_catalog...")
    ctx = MockToolContext()

    # Read by Document ID
    doc_content = read_document("POL-2026-V3", tool_context=ctx)
    assert "POL-2026-V3" in doc_content
    assert "Remote Work & Flexible Hours Policy" in doc_content
    assert ctx.state.get("last_read_doc") == "POL-2026-V3"

    # Read specific section
    sec_content = read_document("POL-2026-V3", section_title="Parental Leave", tool_context=ctx)
    assert "12 weeks" in sec_content

    # List catalog
    catalog = list_documents_catalog(tool_context=ctx)
    assert "POL-2026-V3" in catalog
    assert "SEC-2026-V4" in catalog
    assert "ARCH-2026-V2" in catalog
    assert "FAQ-2026-V1" in catalog
    assert "PROD-2026-V1" in catalog

    print("✅ Successfully verified read_document and list_documents_catalog.")


def test_agent_structure_and_discovery():
    """Verifies that RAG agent and sub-agents are properly constructed and exposed."""
    print("Testing ADK agent hierarchy and discovery entrypoint...")
    rag = create_rag_agent()
    search_sub = create_doc_search_agent()
    sum_sub = create_doc_summarizer_agent()
    basic_search = create_basic_search_agent()

    assert rag.name == "rag_coordinator"
    assert rag.model == "gemini-2.5-flash"
    assert len(rag.tools) >= 3
    assert len(rag.sub_agents) >= 2

    assert search_sub.name == "doc_search_agent"
    assert sum_sub.name == "doc_summarizer_agent"
    assert basic_search.name == "basic_search_agent"
    assert len(basic_search.tools) >= 1

    # Verify discovery entrypoint
    assert root_agent is not None
    assert agent is not None
    assert root_agent.name in ["basic_search_agent", "rag_coordinator"]

    print("✅ Successfully verified agent architecture and discovery exports.")


async def test_runner_session_lifecycle():
    """Verifies ADK Runner initialization and session management."""
    print("Testing ADK Runner session lifecycle...")
    app_name = "test_challenge2_app"
    user_id = "test_user"
    session_id = "test_session_1"

    rag = create_rag_agent()
    session_service = InMemorySessionService()

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    assert session is not None
    assert session.app_name == app_name
    assert session.id == session_id

    runner = Runner(
        agent=rag,
        app_name=app_name,
        session_service=session_service,
    )
    assert runner.agent.name == "rag_coordinator"
    print("✅ ADK Runner session lifecycle verified.")


def test_google_cloud_rag_data_store():
    """Verifies creating and querying a Google Cloud RAG Data Store (RAG Engine / AI Applications / BigQueryML)."""
    print("Testing Google Cloud RAG Data Store (Vertex AI RAG Engine, AI Apps, BigQueryML)...")
    ctx = MockToolContext()

    # Create Vertex AI RAG Engine corpus store
    res_create = create_rag_data_store(
        store_name="test_vertex_rag_corpus",
        display_name="Test Vertex RAG Corpus",
        tool_type="rag_engine",
        tool_context=ctx,
    )
    assert "Vertex AI RAG Engine" in res_create
    assert "ACTIVE" in res_create
    assert ctx.state.get("active_rag_store") == "test_vertex_rag_corpus"

    # Query RAG Data store
    res_query = query_rag_data_store(
        query="parental leave policy",
        store_name="test_vertex_rag_corpus",
        top_k=2,
        tool_context=ctx,
    )
    assert "POL-2026-V3" in res_query
    assert "12 weeks" in res_query
    assert "last_rag_query" in ctx.state

    # List stores
    res_list = list_rag_data_stores(tool_context=ctx)
    assert "test_vertex_rag_corpus" in res_list
    assert "Vertex AI RAG Engine" in res_list

    # Create BigQueryML RAG store
    res_bq = create_rag_data_store(
        store_name="test_bq_rag_store",
        display_name="Test BQ Vector Search Store",
        tool_type="bigquery_ml",
        tool_context=ctx,
    )
    assert "BigQuery ML Vector Search" in res_bq

    print("✅ Successfully verified Google Cloud RAG Data Store creation, querying, and listing.")


def run_all_tests():
    print("=" * 80)
    print("  RUNNING AUTOMATED TEST SUITE FOR CHALLENGE 2: RAG AGENT")
    print("=" * 80)

    test_document_loading_and_parsing()
    test_google_cloud_rag_data_store()
    test_rag_tools_search()
    test_rag_tools_read_and_catalog()
    test_agent_structure_and_discovery()
    asyncio.run(test_runner_session_lifecycle())

    print("\n" + "=" * 80)
    print("  🎉 ALL CHALLENGE 2 TESTS PASSED (100% SUCCESS)")
    print("=" * 80)


if __name__ == "__main__":
    run_all_tests()
