"""Cymbal Retail Customer Service Agent for Challenge 4 (Agent Evaluation)."""

import os
from typing import Optional

from google.adk.agents import Agent
from google.adk.workflow import RetryConfig

try:
    from ..prompts import get_instruction
except (ImportError, ValueError):
    from prompts import get_instruction

MODEL_NAME = "gemini-2.5-flash"
PROMPT_VERSION_ENV_VAR = "CYMBAL_AGENT_PROMPT_VERSION"


def create_customer_service_agent(
    prompt_version: Optional[str] = None,
) -> Agent:
    """Creates the Cymbal Retail Customer Service ADK agent.

    Args:
        prompt_version: Either ``"baseline"`` or ``"revised"``. If ``None``,
            reads ``CYMBAL_AGENT_PROMPT_VERSION`` from the environment
            (defaulting to ``"revised"``).
    """
    resolved_version = (
        prompt_version
        if prompt_version is not None
        else os.environ.get(PROMPT_VERSION_ENV_VAR, "revised")
    ).strip().lower()

    instruction = get_instruction(resolved_version)

    return Agent(
        name="cymbal_customer_service_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(
            max_attempts=4,
            initial_delay=2.0,
            backoff_factor=2.0,
        ),
        description=(
            "Customer Service Specialist for Cymbal Retail that answers "
            "customer questions about return windows, restocking and shipping "
            "fees, price matching, order modifications, and product safety "
            "using Cymbal Retail's official policies and FAQs."
        ),
        instruction=instruction,
    )
