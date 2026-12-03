"""Live Google Search Sub-Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.tools import google_search
from google.adk.workflow import RetryConfig

MODEL = "gemini-2.5-flash"


def create_basic_search_agent() -> Agent:
    """Creates a sub-agent that retrieves live public web information using Google Search."""
    return Agent(
        name="basic_search_agent",
        model=MODEL,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Public web search specialist that uses Google Search to answer live, "
            "real-time, or external internet questions not covered by internal company documents."
        ),
        instruction="""
You are the Live Google Search Specialist.

Your mission is to answer questions requiring real-time, public, or external information from the internet using the 'google_search' tool.

Guidelines:
1. Always use 'google_search' for factual, current, pricing, news, or external technical queries.
2. Summarize the retrieved findings clearly and cite the sources/references returned by Google Search.
3. Do not speculate beyond what search results support.
""",
        tools=[google_search],
    )


# Module-level agent instance
basic_search_agent = create_basic_search_agent()
root_agent = basic_search_agent
agent = basic_search_agent
