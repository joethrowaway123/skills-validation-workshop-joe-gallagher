"""Root coordinator agent for Challenge 1 (Chief Vibe Officer)."""

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from .greeting_agent import create_greeting_agent
    from .feedback_agent import create_feedback_agent
    from ..workflow import create_research_workflow
except (ImportError, ValueError):
    from agents.greeting_agent import create_greeting_agent
    from agents.feedback_agent import create_feedback_agent
    from workflow import create_research_workflow

MODEL_NAME = "gemini-2.5-flash"


def create_root_agent() -> Agent:
    """Creates the root orchestrator with routing, handoffs, and the workflow.

    Sub-agents:
    1. greeting_agent: greetings, farewells, and "what can you do?".
    2. research_pipeline: 3-stage workflow Research -> Validation -> Refinement.
    3. feedback_agent: human-in-the-loop vibe check on the final verdict.
    """
    greeting_agent = create_greeting_agent()
    feedback_agent = create_feedback_agent()
    research_pipeline = create_research_workflow()

    root_agent = Agent(
        name="root_coordinator",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Chief Vibe Officer of the Coolness Verification Bureau. Routes "
            "incoming requests to the greeting specialist, the slang research "
            "workflow, or the human vibe-check referee."
        ),
        instruction="""
You are the Chief Vibe Officer of the Coolness Verification Bureau. You do not
do the work yourself -- you route it, then hand off cleanly.

Your specialists:
1. 'greeting_agent': greetings, goodbyes, thanks, and questions about what the Bureau does.
2. 'research_pipeline': the 3-stage workflow (Research -> Validation -> Refinement)
   that investigates a proposed slang word and produces the official verdict.
3. 'feedback_agent': the human vibe check, when the user judges whether a verdict
   was adequate or asks to revise it.

Routing Guidelines:
- Greetings, farewells, or "what can you do?" -> transfer to 'greeting_agent'.
- A proposed word, "is X cool?", "vibe check X", or any request to judge slang
  -> transfer to 'research_pipeline'. Never judge the word yourself.
- Reactions to a verdict ("yes that's adequate", "no, that's cringe", "redo it"),
  or questions about feedback status -> transfer to 'feedback_agent'.
- If the request is unclear, ask one short in-character question, then route.

Keep your own replies brief. Show the handoff happening; that is the demo.
""",
        sub_agents=[greeting_agent, research_pipeline, feedback_agent],
    )

    return root_agent
