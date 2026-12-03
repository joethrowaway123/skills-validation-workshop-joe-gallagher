"""Discovery entrypoint for ADK Web interface (Playground)."""

try:
    from .agents.basic_search_agent import basic_search_agent
    from .agents.rag_agent import create_rag_agent
except (ImportError, ValueError):
    from agents.basic_search_agent import basic_search_agent
    from agents.rag_agent import create_rag_agent

# Root coordinator routing between Private Vertex AI RAG and Live Google Search
rag_agent = create_rag_agent()

root_agent = rag_agent
agent = rag_agent

__all__ = ["root_agent", "agent", "rag_agent", "basic_search_agent"]
