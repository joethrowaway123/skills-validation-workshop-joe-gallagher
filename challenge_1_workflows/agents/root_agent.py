"""Root Coordinator Agent for Lab 1."""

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
    """Creates the root orchestrator agent with specialized sub-agents and workflows.

    Sub-agents:
    1. greeting_agent: handles conversational pleasantries, hellos, and goodbyes.
    2. research_pipeline: sequential workflow that executes research -> validate -> refine.
    3. feedback_agent: handles human input collection, asks if response is adequate, logs feedback.
    """
    greeting_agent = create_greeting_agent()
    feedback_agent = create_feedback_agent()
    research_pipeline = create_research_workflow()

    root_agent = Agent(
        name="root_coordinator",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Central orchestrator for the multi-agent system. Evaluates incoming user queries "
            "and routes them to the appropriate specialized sub-agent or workflow pipeline."
        ),
        instruction="""
You are the Root Coordinator Agent for this ADK multi-agent architecture.

You manage and route incoming requests across specialized sub-agents and workflow pipelines:
1. 'greeting_agent': Handles casual greetings (e.g., "hi", "hello", "good morning"), farewells (e.g., "bye", "see ya"), and questions about system features.
2. 'research_pipeline': A deterministic 3-stage workflow (Research -> Validation -> Refine) for researching topics, answering analytical queries, or generating technical briefings.
3. 'feedback_agent': Handles user review and quality assurance. Engages when the user provides ratings, critiques, answers whether the output is adequate, or when asking for user approval.

Routing Guidelines:
- If the user provides a greeting, says thank you, or asks what you can do: transfer to 'greeting_agent'.
- If the user asks a factual, technical, analytical, or research question: transfer to 'research_pipeline'.
- If the user provides feedback on a previous output or asks about feedback status: transfer to 'feedback_agent'.
- If in doubt, guide the user on how to use the research workflow and invite their query.
""",
        sub_agents=[greeting_agent, research_pipeline, feedback_agent],
    )

    return root_agent
