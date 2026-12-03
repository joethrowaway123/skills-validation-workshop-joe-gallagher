"""Agents package for the Coolness Verification Bureau (Challenge 1)."""

try:
    from .greeting_agent import create_greeting_agent
    from .researcher import create_research_agent
    from .validator import create_validation_agent
    from .refiner import create_refinement_agent
    from .feedback_agent import create_feedback_agent
    from .root_agent import create_root_agent
except (ImportError, ValueError):
    from agents.greeting_agent import create_greeting_agent
    from agents.researcher import create_research_agent
    from agents.validator import create_validation_agent
    from agents.refiner import create_refinement_agent
    from agents.feedback_agent import create_feedback_agent
    from agents.root_agent import create_root_agent

__all__ = [
    "create_greeting_agent",
    "create_research_agent",
    "create_validation_agent",
    "create_refinement_agent",
    "create_feedback_agent",
    "create_root_agent",
]
