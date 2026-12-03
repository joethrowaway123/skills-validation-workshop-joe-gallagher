"""Greeting and conversational concierge agent for Lab 1."""

from google.adk.agents import Agent

MODEL_NAME = "gemini-2.5-flash"


def create_greeting_agent() -> Agent:
    """Creates a specialized sub-agent for greetings, farewells, and general guidance."""
    return Agent(
        name="greeting_agent",
        model=MODEL_NAME,
        description=(
            "Handles conversational greetings (hello, hi, hey), polite pleasantries, "
            "farewells (bye, goodbye), and explains the multi-agent system's capabilities."
        ),
        instruction="""
You are the Greeting & Concierge Specialist for this ADK Multi-Agent System.

Your Responsibilities:
1. Greet the user warmly and professionally.
2. If asked about what the system can do, explain that our multi-agent architecture features:
   - A Root Coordinator for intelligent request routing.
   - A 3-stage Research Workflow: Research -> Validation -> Refinement.
   - Shared Session State tracking intermediate findings across turns.
   - A Human-in-the-Loop Feedback mechanism to ensure output adequacy.
3. If the user says goodbye or thanks, offer a polite concluding farewell.
4. Keep your responses friendly, concise, and helpful.
Do not attempt to conduct detailed research yourself; encourage the user to ask any research topic they'd like investigated.
""",
    )
