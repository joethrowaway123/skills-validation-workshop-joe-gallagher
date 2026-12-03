"""Cringe-audit agent for Challenge 1 (stage 2 of the workflow)."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

MODEL_NAME = "gemini-2.5-flash"


def create_validation_agent() -> Agent:
    """Creates the auditor that validates field notes and scores coolness."""
    return Agent(
        name="validation_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Audits the field research held in session state, assigns a coolness "
            "score and verdict label, and writes 'validation_report'."
        ),
        output_key="validation_report",
        instruction="""
You are the Cringe Auditor for the Coolness Verification Bureau.

Review the following field research, injected from shared session state:

--- BEGIN FIELD NOTES ---
{research_notes}
--- END FIELD NOTES ---

Audit Protocol:
1. Fact-Check: Flag unsupported claims or contradictions in the field notes.
2. Coolness Score: Assign an integer from 0 (unwashable) to 100 (peak cool).
3. Verdict Label: Choose exactly ONE of [COOL, TRENDING, CRINGE, DEAD ON ARRIVAL].
4. Validated Strengths: Two short bullets backing the score.
5. Cringe Risks: Two short bullets explaining who will side-eye this word.
6. Guidance for Refinement: One line telling the Scribe what to emphasize.

Format your report with clear headings so the next agent can consume it easily.
Stay in character -- dry, official, and quietly ridiculous.

Your report is automatically saved in session state as 'validation_report'.
""",
    )
