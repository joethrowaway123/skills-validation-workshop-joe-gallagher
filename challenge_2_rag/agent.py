"""ADK entry point for Challenge 2: Enterprise RAG & Google Search."""

if __package__:
    from .agents.rag_agent import create_rag_agent
else:
    from agents.rag_agent import create_rag_agent

root_agent = create_rag_agent()
agent = root_agent
rag_agent = root_agent

__all__ = ["root_agent", "agent", "rag_agent"]
