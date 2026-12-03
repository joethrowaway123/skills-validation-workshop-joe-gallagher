"""Discovery entrypoint for ADK Web interface (Playground)."""

from google.adk.agents import Agent
from google.adk.tools import google_search

try:
    from .agents.rag_agent import create_rag_agent
    from .agents.basic_search_agent import create_basic_search_agent
except (ImportError, ValueError):
    from agents.rag_agent import create_rag_agent
    from agents.basic_search_agent import create_basic_search_agent

MODEL = "gemini-2.5-flash"

# 1. Google Search Agent (Required for Challenge 2)
basic_search_agent = Agent(
    name="basic_search_agent",
    model=MODEL,
    description="Agent to answer questions using Google Search.",
    instruction="""I can answer your questions by searching the internet. Just ask me anything!""",
    tools=[google_search],
)

# 2. Enterprise RAG Agent with Google Cloud RAG Data Store & Document Retrieval
rag_agent = create_rag_agent()

# Root discovery entrypoint (RAG Coordinator with Google Search delegation)
root_agent = rag_agent
agent = rag_agent
