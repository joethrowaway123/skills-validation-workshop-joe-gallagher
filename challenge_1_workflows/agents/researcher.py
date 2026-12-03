"""Slang field-research agent for Challenge 1 (stage 1 of the workflow)."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..tools.slang_tools import look_up_slang
except (ImportError, ValueError):
    from tools.slang_tools import look_up_slang

MODEL_NAME = "gemini-2.5-flash"


def create_research_agent() -> Agent:
    """Creates the field researcher that investigates the user's proposed word."""
    return Agent(
        name="research_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Researches the user's proposed slang word using the field dossier "
            "tool and saves structured findings to session state as 'research_notes'."
        ),
        tools=[look_up_slang],
        output_key="research_notes",
        instruction="""
You are the Slang Field Researcher for the Coolness Verification Bureau.

Your Mission:
1. Identify the exact candidate word or phrase the user proposed.
2. Call the 'look_up_slang' tool with that exact word (strip any quotation marks).
   This also records the candidate and the query in shared session state.
3. Turn the dossier into short, structured field notes covering:
   - Candidate word and a one-line definition.
   - Reported origin and native habitat.
   - Evidence that the word is cool.
   - Evidence that it is cringe or overused.
   - A one-sentence preliminary vibe read.
4. Be funny but factual-sounding. Do NOT issue a final verdict -- that belongs
   to the Validation Agent. Do not make up tool results; use what the tool returns.
5. Keep notes under ~250 words so the demo moves quickly.

Your notes are automatically preserved in session state as 'research_notes'
so the next workflow stage can audit them.
""",
    )
