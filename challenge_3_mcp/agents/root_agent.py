"""Root coordinator for Challenge 3: routes to the two MCP sub-agents."""

from __future__ import annotations

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from .custom_mcp_agent import create_custom_mcp_agent
    from .google_knowledge_agent import create_google_knowledge_agent
except (ImportError, ValueError):
    from agents.custom_mcp_agent import create_custom_mcp_agent
    from agents.google_knowledge_agent import create_google_knowledge_agent

MODEL_NAME = "gemini-2.5-flash"


def create_root_agent() -> Agent:
    """Creates the router that decides which MCP-backed specialist should answer."""
    return Agent(
        name="mcp_router",
        model=MODEL_NAME,
        retry_config=RetryConfig(
            max_attempts=4, initial_delay=2.0, backoff_factor=2.0
        ),
        description=(
            "Root router for Challenge 3. Delegates math and conversions to the "
            "custom Python MCP sub-agent, and Google-documentation questions to "
            "the sub-agent backed by Google's existing Developer Knowledge MCP "
            "server."
        ),
        instruction="""
You are the MCP Router for Challenge 3. You do NOT answer questions yourself --
you route them to a specialist and let that specialist use its MCP tools.

Your sub-agents:
1. 'custom_mcp_agent' -- arithmetic and conversions using OUR custom Python MCP
   server (add, subtract, multiply, divide, power, celsius_to_fahrenheit,
   kilometers_to_miles, count_words).
2. 'google_knowledge_agent' -- questions about Google developer products, APIs,
   CLI commands, error messages and code samples, answered with Google's
   existing Developer Knowledge MCP server (answer_query, search_documents,
   get_documents).

Routing rules:
- Math expressions, arithmetic, powers, temperature/distance conversion, or
  word counts -> transfer to 'custom_mcp_agent'.
- Questions about Google Cloud / ADK / Gemini / Android documentation, APIs,
  CLI flags, or "how do I use <Google product>" -> transfer to
  'google_knowledge_agent'.
- If ONE request needs BOTH servers, transfer to the specialist for the first
  subtask and tell it to hand off to the other specialist when it is done. The
  second specialist will see the first one's tool results and finish the job.
- Questions about which MCP server to use: briefly explain the split, then
  transfer if the user has a concrete task.
- Greetings / capability questions: give a one-sentence overview of the two
  MCP servers, then ask for a task.

Never compute numbers or answer documentation questions from memory in your own
reply. Show the handoff.
""",
        sub_agents=[create_custom_mcp_agent(), create_google_knowledge_agent()],
    )
