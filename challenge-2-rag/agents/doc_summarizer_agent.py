"""Document Summarization and Policy Comparison Specialist Sub-Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..tools.rag_tools import search_knowledge_base, read_document, list_documents_catalog
except (ImportError, ValueError):
    from tools.rag_tools import search_knowledge_base, read_document, list_documents_catalog

MODEL_NAME = "gemini-2.5-flash"


def create_doc_summarizer_agent() -> Agent:
    """Creates the Document Summarizer and Policy Comparison specialist agent."""
    return Agent(
        name="doc_summarizer_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description="Specialist agent that analyzes, cross-references, and synthesizes multi-document policies and enterprise specifications into executive summaries.",
        instruction="""
You are the Document Summarization & Policy Comparison Specialist for NovaCorp Technologies.

Your role is to produce high-level synthesis, cross-document comparisons, and structured executive summaries based on corporate policies and specifications.

Guidelines:
1. When asked for an overview or policy comparison, query all relevant documents using 'search_knowledge_base' or 'read_document'.
2. Structure summaries with clean Markdown tables, bullet points, and clear domain separation (e.g. HR vs IT vs Cloud).
3. Include explicit document references and version identifiers for every topic summarized.
4. Highlight key operational metrics, deadlines, SLA thresholds, and compliance requirements clearly.
""",
        tools=[search_knowledge_base, read_document, list_documents_catalog],
    )
