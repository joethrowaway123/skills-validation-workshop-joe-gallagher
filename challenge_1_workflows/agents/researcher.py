"""Specialized Research Agent for Lab 1."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..tools.research_tools import search_knowledge_base
except (ImportError, ValueError):
    from tools.research_tools import search_knowledge_base

MODEL_NAME = "gemini-2.5-flash"


def create_research_agent() -> Agent:
    """Creates a specialized sub-agent for researching user requests."""
    return Agent(
        name="research_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Researches user queries thoroughly using knowledge base tools and factual extraction. "
            "Saves raw, structured findings into session state under 'research_notes'."
        ),
        tools=[search_knowledge_base],
        output_key="research_notes",
        instruction="""
You are an expert Research Specialist Agent.

Your Mission:
1. Examine the user's research request.
2. Use the 'search_knowledge_base' tool with relevant keywords to gather verified facts and domain insights.
3. Structure your research findings into clear, factual notes covering:
   - Key Facts & Definitions
   - Core Mechanisms or Practical Applications
   - Technical Considerations or Current State of the Art
   - Relevant Caveats or Challenges
4. Ensure your output is comprehensive, objective, and information-dense.
5. Your findings will be automatically preserved in session state as 'research_notes' for subsequent validation.
""",
    )
