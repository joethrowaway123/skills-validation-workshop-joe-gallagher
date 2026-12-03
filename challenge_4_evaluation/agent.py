"""Discovery entry point for ADK Web (Playground) and `adk eval`.

``adk web`` and ``adk eval`` look for a module-level ``root_agent`` or ``agent``.
"""

try:
    from .agents.customer_service_agent import create_customer_service_agent
except (ImportError, ValueError):
    from agents.customer_service_agent import create_customer_service_agent

root_agent = create_customer_service_agent()
agent = root_agent
