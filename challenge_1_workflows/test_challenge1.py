"""Automated test suite for Challenge 1: The Coolness Verification Bureau.

Verifies:
1. Agent & workflow instantiation and configuration.
2. Tool execution and session state manipulation.
3. State-passing wiring between the three workflow stages.
4. Root-agent routing/handoff setup and discovery exports.
"""

import asyncio
import os
import sys
from pathlib import Path

# Ensure environment variables for Vertex AI are set
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

# Add both the challenge folder (for `agents` / `tools`) and the repo root
# (for `import challenge_1_workflows` in the discovery test) to sys.path.
CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for path in (str(CHALLENGE_DIR), str(REPO_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from agents.greeting_agent import create_greeting_agent
from agents.researcher import create_research_agent
from agents.validator import create_validation_agent
from agents.refiner import create_refinement_agent
from agents.feedback_agent import create_feedback_agent
from agents.root_agent import create_root_agent
from tools.slang_tools import look_up_slang, record_feedback
from workflow import create_research_workflow, create_vibe_check_workflow


def test_agent_and_workflow_structure():
    """Verifies all agents and the workflow pipeline are constructed properly."""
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
    assert create_vibe_check_workflow().name == "research_pipeline"

    # Root agent check: routing + handoffs require these sub-agents
    root_sub_names = [sa.name for sa in root.sub_agents]
    assert "greeting_agent" in root_sub_names
    assert "research_pipeline" in root_sub_names
    assert "feedback_agent" in root_sub_names


def test_state_passing_wiring():
    """Verifies agents read the artifacts written by earlier stages."""
    assert "{research_notes}" in create_validation_agent().instruction
    assert "{research_notes}" in create_refinement_agent().instruction
    assert "{validation_report}" in create_refinement_agent().instruction
    # Optional placeholder: no crash if the user asks for feedback before a verdict.
    assert "{refined_output?}" in create_feedback_agent().instruction


class MockToolContext:
    """Mock ToolContext for unit-testing state writes without a live session."""

    def __init__(self, initial_state=None):
        self.state = initial_state if initial_state is not None else {}


def test_slang_and_feedback_tools():
    """Verifies tool output and session state updates."""
    ctx = MockToolContext()

    result = look_up_slang(word='"skibidi"', tool_context=ctx)
    assert "FIELD DOSSIER: SKIBIDI" in result
    assert "Cringe Index" in result
    assert ctx.state["slang_word"] == "skibidi"
    assert "skibidi" in ctx.state["search_history"]

    unknown = look_up_slang(word="blorptastic", tool_context=ctx)
    assert "BLORPTASTIC" in unknown
    assert ctx.state["slang_word"] == "blorptastic"
    assert len(ctx.state["search_history"]) == 2

    fb_result = record_feedback(
        is_adequate=True, comments="Best verdict ever!", tool_context=ctx
    )
    assert "APPROVED" in fb_result
    assert ctx.state["human_feedback"]["is_adequate"] is True
    assert ctx.state["human_feedback"]["status"] == "APPROVED"
    assert ctx.state["human_feedback"]["comments"] == "Best verdict ever!"
    assert ctx.state["feedback_status"] == "APPROVED"

    rejected = record_feedback(
        is_adequate=False, comments="Too mean to sigma.", tool_context=ctx
    )
    assert "NEEDS_REVISION" in rejected
    assert ctx.state["feedback_status"] == "NEEDS_REVISION"


async def test_sequential_workflow_execution():
    """Verifies the workflow can be run by an ADK Runner."""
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
    """Verifies the root coordinator initializes with routing sub-agents."""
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


def test_discovery_exports():
    """Verifies `adk web` discovery entry points still export a root agent."""
    import challenge_1_workflows as package
    from challenge_1_workflows.agent import agent, root_agent

    assert package.root_agent.name == "root_coordinator"
    assert root_agent.name == "root_coordinator"
    assert agent is root_agent


if __name__ == "__main__":
    print("Running synchronous unit tests...")
    test_agent_and_workflow_structure()
    test_state_passing_wiring()
    test_slang_and_feedback_tools()
    test_discovery_exports()
    print("✅ Synchronous unit tests passed!\n")

    print("Running async workflow + runner test...")
    asyncio.run(test_sequential_workflow_execution())
    print("✅ Async workflow test passed!\n")

    print("Running async root agent routing test...")
    asyncio.run(test_root_agent_routing())
    print("✅ Async routing test passed!\n")

    print("🎉 ALL TESTS PASSED!")
