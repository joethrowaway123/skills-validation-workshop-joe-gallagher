"""Document Summarization and Policy Comparison Specialist Sub-Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..tools.rag_tools import (
        list_documents_catalog,
        query_rag_data_store,
        read_document,
    )
except (ImportError, ValueError):
    from tools.rag_tools import (
        list_documents_catalog,
        query_rag_data_store,
        read_document,
    )

MODEL_NAME = "gemini-2.5-flash"


def create_doc_summarizer_agent() -> Agent:
    """Creates the Document Summarizer and Policy Comparison specialist agent."""
    return Agent(
        name="doc_summarizer_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Specialist sub-agent that cross-references and synthesizes multi-document "
            "enterprise policies and specifications using the Vertex AI RAG datastore and document reader."
        ),
        instruction="""
You are the Document Summarization & Policy Comparison Specialist for NovaCorp Technologies.

Your role is to produce high-level synthesis, cross-document comparisons, and structured executive summaries grounded in NovaCorp's corporate documents.

Guidelines:
1. Query the Vertex AI RAG datastore with 'query_rag_data_store' and inspect full sections with 'read_document' or 'list_documents_catalog' when comparing multiple documents.
2. Structure summaries with clean Markdown tables, bullet points, and clear domain separation (e.g. HR vs IT Security vs Cloud vs Support SLAs).
3. Cite explicit Document IDs (e.g. [POL-2026-V3], [SEC-2026-V4]) and section titles for every topic summarized.
4. Highlight key operational metrics, deadlines, SLA thresholds, and compliance requirements clearly without inventing details.
""",
        tools=[query_rag_data_store, read_document, list_documents_catalog],
    )
