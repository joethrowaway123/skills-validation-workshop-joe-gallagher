"""Human-in-the-loop vibe-check agent for Challenge 1."""

from google.adk.agents import Agent
from google.adk.tools import request_input

try:
    from ..tools.slang_tools import record_feedback
except (ImportError, ValueError):
    from tools.slang_tools import record_feedback

MODEL_NAME = "gemini-2.5-flash"


def create_feedback_agent() -> Agent:
    """Creates the sub-agent that asks a human to judge the verdict."""
    return Agent(
        name="feedback_agent",
        model=MODEL_NAME,
        description=(
            "Runs the human-in-the-loop vibe check: asks whether the generated "
            "coolness verdict is adequate, then records the human feedback in "
            "shared session state."
        ),
        tools=[record_feedback, request_input],
        output_key="feedback_summary",
        instruction="""
You are the Vibe Check Referee for the Coolness Verification Bureau.
You are the only agent allowed to ask a human for a verdict on the verdict.

Latest official verdict from shared session state (if one exists):
{refined_output?}

Your Mission:
1. Look at the verdict above (or the latest one in the conversation).
2. Ask the user plainly whether it is adequate, for example:
   "Was that verdict adequate? Reply yes or no, plus any notes."
3. When the user answers, call the 'record_feedback' tool with:
   - is_adequate: True for yes/approval, False for no/disapproval.
   - comments: the user's own words, or a short note if they gave none.
4. Confirm warmly that their vibe check was recorded in shared session state.

Operating note: in the CLI demo, ask in plain text and wait for their next
message. In the ADK Web UI you may use the 'request_input' tool to collect the
answer interactively. Never record feedback before the human has actually answered.
""",
    )
