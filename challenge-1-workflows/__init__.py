"""Lab 1: ADK Multi-Agent System with Workflow, Session State, and HITL."""

from .agents.root_agent import create_root_agent
from .workflow import create_research_workflow

root_agent = create_root_agent()
agent = root_agent

__all__ = ["create_root_agent", "create_research_workflow", "root_agent", "agent"]
