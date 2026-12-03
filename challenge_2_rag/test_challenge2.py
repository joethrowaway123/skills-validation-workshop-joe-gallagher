"""Automated test suite for Challenge 2: Enterprise RAG Agent.

Verifies:
1. Document parsing, metadata extraction, and deduplication from docs/.
2. Google Cloud Vertex AI RAG Engine datastore resolution, listing, and querying.
3. Local RAG tools and ToolContext state integration.
4. ADK agent hierarchy (VertexAiRagRetrieval private sub-agent, Google Search sub-agent,
   Policy Summarizer sub-agent, RetryConfig, and AgentTool root routing).
5. ADK Runner initialization and session lifecycle management.
"""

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
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval

from agent import agent, root_agent
from agents.basic_search_agent import create_basic_search_agent
from agents.doc_search_agent import create_doc_search_agent
from agents.doc_summarizer_agent import create_doc_summarizer_agent
from agents.rag_agent import create_rag_agent
from tools.gcs_utils import get_unique_local_documents, load_local_documents
from tools.rag_engine_store import _init_local_fallback_store, resolve_rag_corpus_name
from tools.rag_tools import (
    create_rag_data_store,
    list_documents_catalog,
    list_rag_data_stores,
    query_rag_data_store,
    read_document,
    search_knowledge_base,
)


class MockToolContext:
    """Mock implementation of ToolContext for unit testing tool execution."""

    def __init__(self, initial_state=None):
        self.state = initial_state if initial_state is not None else {}


def test_document_loading_and_parsing():
    """Verifies that synthetic documents in docs/ are properly loaded, parsed, and deduplicated."""
    print("Testing document store loading, parsing, and deduplication...")
    docs = load_local_documents()
    unique_docs = get_unique_local_documents()
    assert len(docs) > 0, "No documents were loaded from docs directory!"
    assert len(unique_docs) == 5, f"Expected 5 unique docs, got {len(unique_docs)}"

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
        assert doc["title"]
        assert doc["category"]
        assert len(doc["sections"]) > 0
        assert len(doc["content"]) > 0

    fallback = _init_local_fallback_store()["novacorp-enterprise-knowledge"]
    assert fallback["document_count"] == 5, (
        f"Expected deduplicated document_count=5, got {fallback['document_count']}"
    )

    print(f"✅ Successfully verified {len(expected_docs)} unique synthetic documents.")


def test_google_cloud_rag_data_store():
    """Verifies resolving, listing, and querying the Google Cloud Vertex AI RAG Engine corpus."""
    print("Testing Google Cloud Vertex AI RAG Engine Data Store...")
    ctx = MockToolContext()

    corpus_name = resolve_rag_corpus_name()
    assert corpus_name.startswith("projects/") and "/ragCorpora/" in corpus_name, (
        f"Unexpected RAG corpus name: {corpus_name}"
    )

    res_create = create_rag_data_store(
        store_name="novacorp-enterprise-knowledge",
        tool_context=ctx,
    )
    assert "ACTIVE" in res_create
    assert ctx.state.get("active_rag_store") == "novacorp-enterprise-knowledge"
    assert ctx.state.get("active_rag_corpus")

    res_query = query_rag_data_store(
        query="parental leave policy",
        top_k=3,
        tool_context=ctx,
    )
    assert "12 weeks" in res_query
    assert ctx.state.get("last_rag_query") == "parental leave policy"
    assert len(ctx.state.get("last_retrieved_docs", [])) > 0

    res_list = list_rag_data_stores(tool_context=ctx)
    assert "novacorp-enterprise-knowledge" in res_list

    print("✅ Successfully verified Google Cloud Vertex AI RAG Engine corpus resolution, querying, and listing.")


def test_rag_tools_search():
    """Verifies search_knowledge_base relevance and ToolContext state tracking."""
    print("Testing search_knowledge_base tool...")
    ctx = MockToolContext()

    result_leave = search_knowledge_base(query="parental leave duration", tool_context=ctx)
    assert "POL-2026-V3" in result_leave
    assert "12 weeks" in result_leave
    assert "parental leave duration" in ctx.state.get("search_history", [])

    result_mfa = search_knowledge_base(query="MFA hardware security keys", tool_context=ctx)
    assert "SEC-2026-V4" in result_mfa
    assert "FIDO2" in result_mfa or "Titan" in result_mfa

    result_gcs = search_knowledge_base(query="Cloud Storage lifecycle transition Nearline", tool_context=ctx)
    assert "ARCH-2026-V2" in result_gcs
    assert "Nearline" in result_gcs

    print("✅ Successfully verified search_knowledge_base relevance and state updates.")


def test_rag_tools_read_and_catalog():
    """Verifies read_document and list_documents_catalog."""
    print("Testing read_document and list_documents_catalog...")
    ctx = MockToolContext()

    doc_content = read_document("POL-2026-V3", tool_context=ctx)
    assert "POL-2026-V3" in doc_content
    assert "Remote Work & Flexible Hours Policy" in doc_content
    assert ctx.state.get("last_read_doc") == "POL-2026-V3"

    sec_content = read_document("POL-2026-V3", section_title="Parental Leave", tool_context=ctx)
    assert "12 weeks" in sec_content

    catalog = list_documents_catalog(tool_context=ctx)
    for doc_id in ["POL-2026-V3", "SEC-2026-V4", "ARCH-2026-V2", "FAQ-2026-V1", "PROD-2026-V1"]:
        assert doc_id in catalog

    print("✅ Successfully verified read_document and list_documents_catalog.")


def test_agent_structure_and_discovery():
    """Verifies ADK multi-agent hierarchy, VertexAiRagRetrieval, Google Search, RetryConfig, and discovery."""
    print("Testing ADK agent hierarchy and discovery entrypoint...")
    rag = create_rag_agent()
    search_sub = create_doc_search_agent()
    sum_sub = create_doc_summarizer_agent()
    basic_search = create_basic_search_agent()

    # Private RAG sub-agent uses VertexAiRagRetrieval as its sole Gemini retrieval tool
    assert search_sub.name == "doc_search_agent"
    assert search_sub.retry_config is not None
    assert len(search_sub.tools) == 1
    assert isinstance(search_sub.tools[0], VertexAiRagRetrieval)
    assert len(search_sub.tools[0].vertex_rag_store.rag_corpora or []) == 1

    # Google Search sub-agent uses google_search + RetryConfig
    assert basic_search.name == "basic_search_agent"
    assert basic_search.retry_config is not None
    assert len(basic_search.tools) == 1

    # Policy summarizer sub-agent has RetryConfig
    assert sum_sub.name == "doc_summarizer_agent"
    assert sum_sub.retry_config is not None

    # Root coordinator routes via AgentTool without sub_agents collision
    assert rag.name == "rag_coordinator"
    assert rag.model == "gemini-2.5-flash"
    assert rag.retry_config is not None
    assert len(rag.sub_agents) == 0, "Sub-agents wrapped in AgentTool should not also be in sub_agents"

    agent_tool_names = {t.agent.name for t in rag.tools if isinstance(t, AgentTool)}
    assert agent_tool_names == {"doc_search_agent", "basic_search_agent", "doc_summarizer_agent"}, (
        f"Unexpected AgentTool set: {agent_tool_names}"
    )

    # Discovery entrypoint exports
    assert root_agent is not None
    assert agent is not None
    assert root_agent.name == "rag_coordinator"
    assert agent.name == "rag_coordinator"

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


def run_all_tests():
    print("=" * 80)
    print("  RUNNING AUTOMATED TEST SUITE FOR CHALLENGE 2: VERTEX AI RAG + GOOGLE SEARCH")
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
