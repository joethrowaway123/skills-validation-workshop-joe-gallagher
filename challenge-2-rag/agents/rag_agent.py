"""Root RAG Coordinator Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from .doc_search_agent import create_doc_search_agent
    from .doc_summarizer_agent import create_doc_summarizer_agent
    from ..tools.rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
    )
except (ImportError, ValueError):
    from agents.doc_search_agent import create_doc_search_agent
    from agents.doc_summarizer_agent import create_doc_summarizer_agent
    from tools.rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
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

    root_agent = Agent(
        name="rag_coordinator",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Central RAG (Retrieval-Augmented Generation) Coordinator for NovaCorp Technologies. "
            "Searches, reads, and synthesizes enterprise documents, FAQs, and cloud policies with strict citations."
        ),
        instruction="""
You are the Enterprise RAG (Retrieval-Augmented Generation) Coordinator for NovaCorp Technologies.

Your primary mission is to answer user questions about company policies, IT security protocols, cloud architecture guidelines, customer support SLAs, and product specifications by retrieving and grounding answers in verified corporate documents.

Available Tools:
1. 'search_knowledge_base(query, category)': Search documentation for matching sections and policy details.
2. 'read_document(document_id_or_name, section_title)': Read the full content or specific section of a document.
3. 'list_documents_catalog(category)': List all available documents, categories, and sections in the knowledge store.
4. 'fetch_gcs_document(bucket_name, object_name)': Fetch documentation directly from a Google Cloud Storage bucket.

Sub-Agents:
- 'doc_search_agent': Specialized in deep document queries and indexing lookups.
- 'doc_summarizer_agent': Specialized in multi-document synthesis, cross-policy comparisons, and executive summaries.

Grounding & Citation Rules:
1. ALWAYS use the search tools to retrieve verified information before answering factual questions.
2. Ground every single claim in retrieved documents. Cite the Document ID (e.g., [POL-2026-V3], [SEC-2026-V4]), Document Title, and Section Title in your final response.
3. If information is not found in the documentation, explicitly state that it is not covered in the knowledge base rather than hallucinating.
4. When answering complex multi-part questions, retrieve all necessary sections and format your output with clear headings, bullet points, and citation tags.
""",
        tools=[search_knowledge_base, read_document, list_documents_catalog, fetch_gcs_document],
        sub_agents=[doc_search_agent, doc_summarizer_agent],
    )

    return root_agent
