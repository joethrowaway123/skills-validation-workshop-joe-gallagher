"""Challenge 4: Systematic Agent Evaluation with the ADK Evaluation API."""

import sys
from pathlib import Path

# Ensure both the challenge folder and repository root are on sys.path so that
# `adk eval` (which imports __init__.py via file location) can resolve both
# relative package imports and custom metric dotted paths like
# `challenge_4_evaluation.evals.custom_metrics.policy_grounded_factuality`.
_CHALLENGE_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _CHALLENGE_DIR.parent
for _path in (str(_REPO_ROOT), str(_CHALLENGE_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from . import agent
from .agent import root_agent
from .agents.customer_service_agent import create_customer_service_agent

__all__ = ["agent", "root_agent", "create_customer_service_agent"]
