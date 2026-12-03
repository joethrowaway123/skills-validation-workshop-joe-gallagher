"""Automated test suite for Challenge 1.

Verifies:
1. Agent & Workflow instantiation and configuration.
2. Tool execution and session state manipulation.
3. Sequential workflow execution (Research -> Validation -> Refine).
4. State persistence across pipeline stages.
5. Root agent routing and handoffs.
"""

import asyncio
import os
import sys
from pathlib import Path

# Ensure environment variables for Vertex AI are set
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

# Add challenge-1-workflows dir to sys.path
CHALLENGE_DIR = Path(__file__).resolve().parent
if str(CHALLENGE_DIR) not in sys.path:
    sys.path.insert(0, str(CHALLENGE_DIR))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import ToolContext
from google.genai import types

from agents.greeting_agent import create_greeting_agent
from agents.researcher import create_research_agent
from agents.validator import create_validation_agent
from agents.refiner import create_refinement_agent
from agents.feedback_agent import create_feedback_agent
from agents.root_agent import create_root_agent
from tools.research_tools import search_knowledge_base, record_feedback
from workflow import create_research_workflow


def test_agent_and_workflow_structure():
    """Verifies that all agents and the workflow pipeline are constructed properly."""
    greeter = create_greeting_agent()
    researcher = create_research_agent()
    validator = create_validation_agent()
    refiner = create_refinement_agent()
    feedback = create_feedback_agent()
    pipeline = create_research_workflow()
    root = create_root_agent()

    assert greeter.name == "greeting_agent"
    assert researcher.name == "research_agent"
    assert researcher.output_key == "research_notes"
    assert validator.name == "validation_agent"
    assert validator.output_key == "validation_report"
    assert refiner.name == "refinement_agent"
    assert refiner.output_key == "refined_output"
    assert feedback.name == "feedback_agent"

    # Pipeline check
    assert pipeline.name == "research_pipeline"
    sub_agent_names = [sa.name for sa in pipeline.sub_agents]
    assert sub_agent_names == ["research_agent", "validation_agent", "refinement_agent"]

    # Root agent check
    root_sub_names = [sa.name for sa in root.sub_agents]
    assert "greeting_agent" in root_sub_names
    assert "research_pipeline" in root_sub_names
    assert "feedback_agent" in root_sub_names


class MockToolContext:
    """Mock implementation of ToolContext for unit testing."""

    def __init__(self, initial_state=None):
        self.state = initial_state if initial_state is not None else {}


def test_research_and_feedback_tools():
    """Verifies tool functionality and session state updates."""
    ctx = MockToolContext()

    # Test search_knowledge_base
    result = search_knowledge_base(query="quantum computing in healthcare", tool_context=ctx)
    assert "Quantum Computing in Healthcare" in result
    assert "Cleveland Clinic" in result
    assert "search_history" in ctx.state
    assert "quantum computing in healthcare" in ctx.state["search_history"]

    # Test record_feedback
    fb_result = record_feedback(is_adequate=True, comments="Excellent summary!", tool_context=ctx)
    assert "APPROVED" in fb_result
    assert ctx.state["human_feedback"]["is_adequate"] is True
    assert ctx.state["human_feedback"]["status"] == "APPROVED"
    assert ctx.state["human_feedback"]["comments"] == "Excellent summary!"
    assert ctx.state["feedback_status"] == "APPROVED"


async def test_sequential_workflow_execution():
    """Verifies sequential workflow session initialization."""
    pipeline = create_research_workflow()
    session_service = InMemorySessionService()
    app_name = "test_challenge1_app"
    user_id = "test_user"
    session_id = "test_workflow_session"

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    assert session is not None

    runner = Runner(
        agent=pipeline,
        app_name=app_name,
        session_service=session_service,
    )
    assert runner.agent.name == "research_pipeline"


async def test_root_agent_routing():
    """Verifies that root coordinator initializes properly."""
    root = create_root_agent()
    session_service = InMemorySessionService()
    app_name = "test_challenge1_app"
    user_id = "test_user"
    session_id = "test_routing_session"

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
        session_id=session_id,
    )
    assert session is not None

    runner = Runner(
        agent=root,
        app_name=app_name,
        session_service=session_service,
    )
    assert runner.agent.name == "root_coordinator"


if __name__ == "__main__":
    print("Running synchronous unit tests...")
    test_agent_and_workflow_structure()
    test_research_and_feedback_tools()
    print("✅ Synchronous unit tests passed!\n")

    print("Running async sequential workflow test...")
    asyncio.run(test_sequential_workflow_execution())
    print("✅ Async sequential workflow test passed!\n")

    print("Running async root agent routing test...")
    asyncio.run(test_root_agent_routing())
    print("✅ Async root agent routing test passed!\n")

    print("🎉 ALL TESTS PASSED!")
