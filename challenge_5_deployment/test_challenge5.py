#!/usr/bin/env python3
"""Offline tests for Challenge 5 (standalone workout coach ADK app).

All tests run without calling Vertex AI. A deterministic stub ``BaseLlm``
exercises the ADK Runner + Session pipeline.

Usage:
    python3 challenge_5_deployment/test_challenge5.py
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import os
import re
import sys
import unittest
from pathlib import Path

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for _p in (str(REPO_ROOT), str(CHALLENGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.agents import Agent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.workflow import RetryConfig
from google.genai import types as genai_types

from challenge_5_deployment.agent import (
    AGENT_NAME,
    MODEL_NAME,
    WORKOUT_COACH_INSTRUCTION,
    create_workout_coach_agent,
)


class _StubLlm(BaseLlm):
    """Deterministic stub LLM for offline ADK Runner integration tests."""

    model: str = "stub-workout-gemini"
    canned_text: str = (
        "3-day full-body plan: 5-minute warm-up, squats 3x8, rest 60 seconds, "
        "and a cool-down. Progression: add one rep per week when all sets hit "
        "the target. Check with a clinician about shoulder pain."
    )

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"stub-.*"]

    async def generate_content_async(self, llm_request, stream: bool = False):
        del llm_request, stream
        yield LlmResponse(
            content=genai_types.Content(
                role="model",
                parts=[genai_types.Part.from_text(text=self.canned_text)],
            ),
            turn_complete=True,
        )


class TestChallenge5Unit(unittest.TestCase):
    """Deterministic unit tests for the agent factory and discovery exports."""

    def test_agent_factory_configuration(self):
        agent = create_workout_coach_agent()
        self.assertIsInstance(agent, Agent)
        self.assertEqual(agent.name, AGENT_NAME)
        self.assertEqual(agent.model, MODEL_NAME)
        self.assertEqual(agent.instruction, WORKOUT_COACH_INSTRUCTION)
        self.assertIsInstance(agent.retry_config, RetryConfig)
        self.assertEqual(agent.retry_config.max_attempts, 4)
        self.assertEqual(agent.retry_config.initial_delay, 2.0)
        self.assertEqual(agent.retry_config.backoff_factor, 2.0)

    def test_adk_discovery_exports(self):
        pkg = importlib.import_module("challenge_5_deployment")
        agent_mod = importlib.import_module("challenge_5_deployment.agent")
        self.assertEqual(pkg.root_agent.name, AGENT_NAME)
        self.assertEqual(agent_mod.root_agent.name, AGENT_NAME)
        self.assertIs(agent_mod.agent, agent_mod.root_agent)
        self.assertIs(pkg.root_agent, agent_mod.root_agent)

    def test_instruction_covers_planning_and_safety(self):
        required_fragments = [
            "goal",
            "experience level",
            "equipment",
            "warm-up",
            "sets x reps",
            "rest periods",
            "progression rule",
            "injuries",
            "qualified clinician",
            "bodyweight alternatives",
        ]
        for fragment in required_fragments:
            self.assertIn(fragment, WORKOUT_COACH_INSTRUCTION)

    def test_app_is_standalone(self):
        """No source file in this app may import from challenges 1-4."""
        forbidden_import = re.compile(
            r"^\s*(?:from|import)\s+challenge_[1-4]_", re.MULTILINE
        )
        for source in sorted(CHALLENGE_DIR.glob("*.py")):
            text = source.read_text(encoding="utf-8")
            self.assertIsNone(
                forbidden_import.search(text),
                f"{source.name} imports another challenge package",
            )

    def test_deployment_scaffolding(self):
        requirements = (CHALLENGE_DIR / "requirements.txt").read_text(
            encoding="utf-8"
        )
        self.assertIn("google-adk", requirements)
        deploy_script = (CHALLENGE_DIR / "deploy.sh").read_text(encoding="utf-8")
        self.assertIn("adk deploy cloud_run", deploy_script)
        self.assertIn("--confirm", deploy_script)
        self.assertTrue(os.access(CHALLENGE_DIR / "deploy.sh", os.X_OK))
        self.assertTrue((CHALLENGE_DIR / "README.md").exists())

    def test_local_ui_launcher(self):
        """The primary launcher uses the standard ADK Web UI, not Docker."""
        launcher = CHALLENGE_DIR / "run_app.sh"
        self.assertTrue(launcher.exists())
        self.assertTrue(os.access(launcher, os.X_OK))
        text = launcher.read_text(encoding="utf-8")
        self.assertIn("adk web", text)
        self.assertIn("--allow_origins", text)
        self.assertIn("challenge_5_deployment", text)
        for forbidden in ("docker run", "docker build", "adk deploy", "gcloud run"):
            self.assertNotIn(forbidden, text.lower())


class TestChallenge5IntegrationOffline(unittest.TestCase):
    """Offline ADK Runner + Session integration test using the stub LLM."""

    def test_runner_returns_workout_plan(self):
        async def _run():
            stub_agent = Agent(
                name=AGENT_NAME,
                model=_StubLlm(),
                instruction=WORKOUT_COACH_INSTRUCTION,
            )
            session_service = InMemorySessionService()
            await session_service.create_session(
                app_name="challenge_5_deployment",
                user_id="test_user",
                session_id="test_workout_session",
            )
            runner = Runner(
                agent=stub_agent,
                app_name="challenge_5_deployment",
                session_service=session_service,
            )
            content = genai_types.Content(
                role="user",
                parts=[
                    genai_types.Part.from_text(
                        text="Build me a beginner 3-day workout plan."
                    )
                ],
            )
            response_text = ""
            async for event in runner.run_async(
                user_id="test_user",
                session_id="test_workout_session",
                new_message=content,
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    response_text = "".join(
                        p.text for p in event.content.parts if getattr(p, "text", None)
                    )
            return response_text

        response = asyncio.run(_run())
        self.assertIn("3-day", response)
        self.assertIn("warm-up", response)
        self.assertIn("Progression:", response)


def main() -> int:
    parser = argparse.ArgumentParser(description="Challenge 5 offline tests")
    parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
