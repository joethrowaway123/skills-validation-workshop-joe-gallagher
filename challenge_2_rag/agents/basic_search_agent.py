"""Basic Google Search Agent for Challenge 2."""

from google.adk.agents import Agent
from google.adk.tools import google_search

MODEL = "gemini-2.5-flash"


def create_basic_search_agent() -> Agent:
    """Creates a basic search agent that answers questions using Google Search."""
    return Agent(
        name="basic_search_agent",
        model=MODEL,
        description="Agent to answer questions using Google Search.",
        instruction="""I can answer your questions by searching the internet. Just ask me anything!""",
        tools=[google_search],
    )


# Module-level agent instance
basic_search_agent = create_basic_search_agent()
root_agent = basic_search_agent
agent = basic_search_agent
