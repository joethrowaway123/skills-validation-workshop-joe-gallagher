"""Discovery entry point for ADK Web (Playground).

``adk web`` looks for a module-level ``root_agent`` or ``agent`` here.
"""

try:
    from .agents.root_agent import create_root_agent
except (ImportError, ValueError):
    from agents.root_agent import create_root_agent

root_agent = create_root_agent()
agent = root_agent
