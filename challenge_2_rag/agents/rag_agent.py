"""Root RAG Coordinator Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool
from google.adk.workflow import RetryConfig

try:
    from .basic_search_agent import create_basic_search_agent
    from .doc_search_agent import create_doc_search_agent
    from .doc_summarizer_agent import create_doc_summarizer_agent
    from ..tools.rag_tools import (
        create_rag_data_store,
        fetch_gcs_document,
        list_documents_catalog,
        list_rag_data_stores,
        query_rag_data_store,
        read_document,
    )
except (ImportError, ValueError):
    from agents.basic_search_agent import create_basic_search_agent
    from agents.doc_search_agent import create_doc_search_agent
    from agents.doc_summarizer_agent import create_doc_summarizer_agent
    from tools.rag_tools import (
        create_rag_data_store,
        fetch_gcs_document,
        list_documents_catalog,
        list_rag_data_stores,
        query_rag_data_store,
        read_document,
    )

MODEL_NAME = "gemini-2.5-flash"


def create_rag_agent() -> Agent:
    """Creates the root RAG Coordinator that routes between Private Vertex AI RAG and Google Search.

    Architecture:
    - Private RAG sub-agent (`doc_search_agent`): Grounded via ADK `VertexAiRagRetrieval`
      against the live Google Cloud Vertex AI RAG Engine corpus.
    - Public Google Search sub-agent (`basic_search_agent`): Grounded via ADK `google_search`.
    - Multi-document Synthesis sub-agent (`doc_summarizer_agent`): Synthesizes cross-policy
      comparisons using `query_rag_data_store` and `read_document`.
    - All specialized sub-agents are wrapped via `AgentTool` so the root coordinator can
      route to one or combine multiple grounding sources in a single turn without hitting
      Gemini's single-built-in-tool-per-agent limit.
    """
    doc_search_agent = create_doc_search_agent()
    doc_summarizer_agent = create_doc_summarizer_agent()
    basic_search = create_basic_search_agent()

    root_agent = Agent(
        name="rag_coordinator",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Root router agent for NovaCorp Technologies that routes internal corporate "
            "questions to the Private Vertex AI RAG sub-agent (`doc_search_agent`), live web "
            "questions to the Google Search sub-agent (`basic_search_agent`), and multi-document "
            "comparisons to `doc_summarizer_agent`."
        ),
        instruction="""
You are the Root Grounding Router & Enterprise RAG Coordinator for NovaCorp Technologies.

Your job is to inspect each user question and route it to the appropriate grounding sub-agent or tool:

1. **Private Enterprise Knowledge (Vertex AI RAG Engine):**
   - Call `'doc_search_agent'` (backed by Google Cloud Vertex AI RAG Engine) for questions about NovaCorp company policies, HR benefits, IT security/MFA protocols, cloud architecture guidelines, customer support SLAs, or NovaCorp product specs/pricing.
   - Call `'doc_summarizer_agent'` when the user asks to compare, cross-reference, or summarize multiple NovaCorp policies or documents.
   - Use `'query_rag_data_store'`, `'read_document'`, `'list_documents_catalog'`, `'list_rag_data_stores'`, `'create_rag_data_store'`, or `'fetch_gcs_document'` when the user explicitly asks to inspect the RAG datastore, read a specific Document ID/section, list available documents, or read directly from a GCS bucket.

2. **Live Public Web Information (Google Search):**
   - Call `'basic_search_agent'` (backed by live Google Search) when the question asks for current public information, real-time web facts, market prices, external news/documentation, or when the private NovaCorp RAG corpus does not contain the answer.

3. **Hybrid Queries (Internal RAG + Public Web):**
   - When a question combines internal company rules with external/live information (e.g., comparing NovaCorp's home office stipend against current standing desk prices), call BOTH `'doc_search_agent'` (or `'read_document'`) AND `'basic_search_agent'`, then synthesize a clear final answer.

Grounding & Citation Rules:
- Always cite NovaCorp Document IDs (e.g., `[POL-2026-V3]`, `[SEC-2026-V4]`, `[ARCH-2026-V2]`, `[FAQ-2026-V1]`, `[PROD-2026-V1]`), titles, and sections for internal facts.
- Clearly distinguish between internal NovaCorp policy facts and live Google Search web findings.
- Never fabricate policy rules, figures, or search results.
""",
        tools=[
            AgentTool(agent=doc_search_agent),
            AgentTool(agent=basic_search),
            AgentTool(agent=doc_summarizer_agent),
            query_rag_data_store,
            read_document,
            list_documents_catalog,
            list_rag_data_stores,
            create_rag_data_store,
            fetch_gcs_document,
        ],
    )

    return root_agent
