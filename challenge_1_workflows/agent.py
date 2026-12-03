"""ADK Web GUI entry point for Lab 1.

This module exposes `root_agent` for ADK discovery (used by `adk web`).
"""

from .agents.root_agent import create_root_agent

# ADK Web looks for module-level `root_agent` or `agent`
root_agent = create_root_agent()
agent = root_agent
