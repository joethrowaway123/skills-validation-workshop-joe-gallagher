"""Challenge 5: Deployable, standalone workout coaching ADK agent."""

from . import agent as agent
from .agent import (
    AGENT_NAME,
    MODEL_NAME,
    WORKOUT_COACH_INSTRUCTION,
    create_workout_coach_agent,
    root_agent,
)

__all__ = [
    "agent",
    "root_agent",
    "create_workout_coach_agent",
    "AGENT_NAME",
    "MODEL_NAME",
    "WORKOUT_COACH_INSTRUCTION",
]
