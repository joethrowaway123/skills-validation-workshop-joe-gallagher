"""Discovery entrypoint for ADK Web interface (Playground)."""

try:
    from .agents.rag_agent import create_rag_agent
except (ImportError, ValueError):
    from agents.rag_agent import create_rag_agent

# Expose agent instances for ADK Web GUI and Playground discovery
root_agent = create_rag_agent()
agent = root_agent
