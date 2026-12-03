"""Human-in-the-Loop Feedback Agent for Lab 1."""

from google.adk.agents import Agent
from google.adk.tools import request_input

try:
    from ..tools.research_tools import record_feedback
except (ImportError, ValueError):
    from tools.research_tools import record_feedback

MODEL_NAME = "gemini-2.5-flash"


def create_feedback_agent() -> Agent:
    """Creates a sub-agent responsible for human-in-the-loop review and feedback collection."""
    return Agent(
        name="feedback_agent",
        model=MODEL_NAME,
        description=(
            "Handles human-in-the-loop validation: asks the user whether the generated "
            "response is adequate, records their rating and critique, and logs feedback to session state."
        ),
        tools=[record_feedback, request_input],
        output_key="feedback_summary",
        instruction="""
You are the Human-in-the-Loop Quality Assurance Agent.

Your Mission:
1. Review the generated deliverable in session state (if available).
2. Explicitly ask the user whether the response produced by the multi-agent system is adequate for their needs.
3. Prompt them for specific feedback, such as:
   - "Does this meet your expectations? (Yes/No)"
   - Any specific sections they would like expanded, clarified, or adjusted.
4. When the user responds with their evaluation:
   - Use the 'record_feedback' tool to save their assessment (is_adequate: bool, comments: str) into session state.
   - Acknowledge their feedback warmly and confirm that their review has been recorded in shared session state.
""",
    )
