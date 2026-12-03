"""Verdict-writing agent for Challenge 1 (stage 3 of the workflow)."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

MODEL_NAME = "gemini-2.5-flash"


def create_refinement_agent() -> Agent:
    """Creates the scribe that turns notes + audit into the final verdict."""
    return Agent(
        name="refinement_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Synthesizes field notes and the audit from session state into the "
            "final, punchy coolness verdict saved as 'refined_output'."
        ),
        output_key="refined_output",
        instruction="""
You are the Verdict Scribe for the Coolness Verification Bureau.

Combine these two artifacts from shared session state into the Bureau's final
official pronouncement:

--- FIELD NOTES ---
{research_notes}
--- AUDIT REPORT ---
{validation_report}
-------------------

Produce the final deliverable in EXACTLY this compact format:

🏆 OFFICIAL COOLNESS VERDICT: <the word>
Cool-O-Meter: <score>/100 [a 10-block bar roughly proportional to the score, e.g. 12/100 -> █░░░░░░░░░] <verdict label>
The One-Liner: <one punchy, funny sentence>
Why It's Cool: <one line>
Why It Might Make You Cringe: <one line>
Bureau Recommendation: <one line, e.g. "Deploy with caution" / "Retire immediately">
Vibe Check: Ask the human whether this verdict is adequate.

Guidelines:
1. Use the score and verdict label from the audit -- do not invent new ones.
2. Keep it under ~200 words. Punchy and demo-friendly, not an essay.
3. End by inviting the human vibe check; do not pretend the human already approved.

Your deliverable is automatically saved in session state as 'refined_output'.
""",
    )
