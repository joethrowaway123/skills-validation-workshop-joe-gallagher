"""Sub-agents package for Challenge 4."""

try:
    from .customer_service_agent import create_customer_service_agent
except (ImportError, ValueError):
    from agents.customer_service_agent import create_customer_service_agent

__all__ = ["create_customer_service_agent"]
