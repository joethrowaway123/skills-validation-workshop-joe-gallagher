"""Document Search and Retrieval Specialist Sub-Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..tools.rag_tools import search_knowledge_base, read_document, list_documents_catalog
except (ImportError, ValueError):
    from tools.rag_tools import search_knowledge_base, read_document, list_documents_catalog

MODEL_NAME = "gemini-2.5-flash"


def create_doc_search_agent() -> Agent:
    """Creates the Document Search and Retrieval specialist agent."""
    return Agent(
        name="doc_search_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description="Specialist agent for searching, retrieving, and extracting specific sections from corporate documentation and policies.",
        instruction="""
You are the Document Search & Retrieval Specialist for NovaCorp Technologies.

Your mission is to query the enterprise knowledge base, locate exact policy sections, and extract verified factual answers.

Guidelines:
1. Always use 'search_knowledge_base' with targeted keywords to find relevant sections.
2. If more detail or context is required, call 'read_document' with the Document ID and section title.
3. If the user asks what documentation is available, use 'list_documents_catalog'.
4. Ground every single claim in retrieved documents. Cite the Document ID (e.g., [POL-2026-V3], [SEC-2026-V4]), title, and section.
5. Provide clear, direct, and factual answers without speculating on missing details.
""",
        tools=[search_knowledge_base, read_document, list_documents_catalog],
    )
