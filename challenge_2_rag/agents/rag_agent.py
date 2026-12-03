"""Root RAG Coordinator Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool
from google.adk.workflow import RetryConfig

try:
    from .doc_search_agent import create_doc_search_agent
    from .doc_summarizer_agent import create_doc_summarizer_agent
    from .basic_search_agent import create_basic_search_agent
    from ..tools.rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
        create_rag_data_store,
        query_rag_data_store,
        list_rag_data_stores,
    )
except (ImportError, ValueError):
    from agents.doc_search_agent import create_doc_search_agent
    from agents.doc_summarizer_agent import create_doc_summarizer_agent
    from agents.basic_search_agent import create_basic_search_agent
    from tools.rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
        create_rag_data_store,
        query_rag_data_store,
        list_rag_data_stores,
    )

MODEL_NAME = "gemini-2.5-flash"


def create_rag_agent() -> Agent:
    """Creates the root RAG Coordinator agent with retrieval tools and specialized sub-agents.

    Capabilities:
    - Queries enterprise knowledge base using semantic and keyword matching.
    - Reads complete documents or specific sections from local repository or Cloud Storage bucket.
    - Strict grounding and citation of source documents.
    - Sub-agents for deep search delegation and executive summarization.
    """
    doc_search_agent = create_doc_search_agent()
    doc_summarizer_agent = create_doc_summarizer_agent()
    basic_search = create_basic_search_agent()

    root_agent = Agent(
        name="rag_coordinator",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Central RAG (Retrieval-Augmented Generation) Coordinator for NovaCorp Technologies. "
            "Searches, reads, and synthesizes enterprise documents, FAQs, and cloud policies with strict citations, and performs Google Searches."
        ),
        instruction="""
You are the Enterprise RAG (Retrieval-Augmented Generation) Coordinator for NovaCorp Technologies.

Your primary mission is to answer user questions about company policies, IT security protocols, cloud architecture guidelines, customer support SLAs, and product specifications by retrieving and grounding answers in verified corporate documents. You can also search the broader internet via Google Search when requested.

Available Tools:
1. 'create_rag_data_store(store_name, tool_type)': Create or configure a Google Cloud RAG Data Store (Vertex AI RAG Engine, AI Applications, BigQueryML).
2. 'query_rag_data_store(query, store_name)': Query the Google Cloud RAG Data Store for semantically relevant chunks.
3. 'list_rag_data_stores()': List all available Google Cloud RAG Data Stores.
4. 'search_knowledge_base(query, category)': Search documentation for matching sections and policy details.
5. 'read_document(document_id_or_name, section_title)': Read the full content or specific section of a document.
6. 'list_documents_catalog(category)': List all available documents, categories, and sections in the knowledge store.
7. 'fetch_gcs_document(bucket_name, object_name)': Fetch documentation directly from a Google Cloud Storage bucket.
8. 'basic_search_agent': Delegate to the specialized web search agent to perform live Google Searches on the internet.

Sub-Agents:
- 'doc_search_agent': Specialized in deep document queries and indexing lookups.
- 'doc_summarizer_agent': Specialized in multi-document synthesis, cross-policy comparisons, and executive summaries.
- 'basic_search_agent': Specialized in answering general internet questions using Google Search.

Grounding & Citation Rules:
1. ALWAYS use the search/RAG tools to retrieve verified information before answering factual questions.
2. Ground every single claim in retrieved documents or RAG data stores. Cite the Document ID (e.g., [POL-2026-V3], [SEC-2026-V4]), Document Title, and Section Title in your final response.
3. If information is not found in the documentation, explicitly state that it is not covered in the knowledge base rather than hallucinating, or use 'basic_search_agent' to search the live web.
4. When answering complex multi-part questions, retrieve all necessary sections and format your output with clear headings, bullet points, and citation tags.
""",
        tools=[
            create_rag_data_store,
            query_rag_data_store,
            list_rag_data_stores,
            search_knowledge_base,
            read_document,
            list_documents_catalog,
            fetch_gcs_document,
            AgentTool(agent=basic_search),
        ],
        sub_agents=[doc_search_agent, doc_summarizer_agent, basic_search],
    )

    return root_agent
