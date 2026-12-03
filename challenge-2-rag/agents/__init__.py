"""Agents package for Challenge 2 RAG."""

try:
    from .rag_agent import create_rag_agent
    from .doc_search_agent import create_doc_search_agent
    from .doc_summarizer_agent import create_doc_summarizer_agent
except (ImportError, ValueError):
    from agents.rag_agent import create_rag_agent
    from agents.doc_search_agent import create_doc_search_agent
    from agents.doc_summarizer_agent import create_doc_summarizer_agent

__all__ = [
    "create_rag_agent",
    "create_doc_search_agent",
    "create_doc_summarizer_agent",
]
