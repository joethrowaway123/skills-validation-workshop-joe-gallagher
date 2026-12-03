#!/usr/bin/env python3
"""Unit and integration tests for Challenge 4 (ADK Agent Evaluation).

Default execution runs deterministic unit tests + mocked ADK Runner/Eval
integration tests (no live LLM calls). Pass ``--live`` to also run live
Vertex AI integration tests against Gemini (`gemini-2.5-flash`).

Usage:
    python3 challenge_4_evaluation/test_challenge4.py
    python3 challenge_4_evaluation/test_challenge4.py --live
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for _p in (str(REPO_ROOT), str(CHALLENGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.agents import Agent
from google.adk.evaluation.agent_evaluator import AgentEvaluator
from google.adk.evaluation.eval_case import Invocation
from google.adk.evaluation.eval_config import (
    EvalConfig,
    get_eval_metrics_from_config,
)
from google.adk.evaluation.eval_metrics import EvalMetric, EvalStatus
from google.adk.evaluation.eval_set import EvalSet
from google.adk.evaluation.metric_evaluator_registry import (
    DEFAULT_METRIC_EVALUATOR_REGISTRY,
    register_custom_metrics_from_config,
)
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.workflow import RetryConfig
from google.genai import types as genai_types

from challenge_4_evaluation.agents.customer_service_agent import (
    MODEL_NAME,
    PROMPT_VERSION_ENV_VAR,
    create_customer_service_agent,
)
from challenge_4_evaluation.evals.custom_metrics import policy_grounded_factuality
from challenge_4_evaluation.policies import CYMBAL_POLICY_REFERENCE
from challenge_4_evaluation.prompts import (
    BASELINE_INSTRUCTION,
    REVISED_INSTRUCTION,
    get_instruction,
)

EVALSET_PATH = CHALLENGE_DIR / "evals" / "cymbal_customer_service.evalset.json"
CONFIG_PATH = CHALLENGE_DIR / "evals" / "test_config.json"


class _StubLlm(BaseLlm):
    """Deterministic stub BaseLlm for offline ADK Runner integration tests."""

    model: str = "stub-gemini"
    canned_text: str = (
        "Yes, small kitchen appliances like blenders have a 30-day return window. "
        "Non-members have a $6.95 return shipping deduction, and refunds process "
        "within 5-7 business days after inspection."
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


class TestChallenge4Unit(unittest.TestCase):
    """Deterministic unit tests for policies, prompts, agent factory, and eval config."""

    def test_policy_reference_contains_core_rules(self):
        required_fragments = [
            "30 calendar days",
            "15 calendar days",
            "15% restocking fee",
            "$6.95",
            "7 calendar days",
            "14 calendar days",
            ".97",
            "safety@cymbalretail.example",
            "60 minutes",
            "Tier 2 Support Supervisor",
        ]
        for fragment in required_fragments:
            self.assertIn(fragment, CYMBAL_POLICY_REFERENCE)

    def test_prompt_versions_and_embedding(self):
        self.assertIn(CYMBAL_POLICY_REFERENCE, BASELINE_INSTRUCTION)
        self.assertIn(CYMBAL_POLICY_REFERENCE, REVISED_INSTRUCTION)
        self.assertGreater(len(REVISED_INSTRUCTION), len(BASELINE_INSTRUCTION))
        self.assertEqual(get_instruction("baseline"), BASELINE_INSTRUCTION)
        self.assertEqual(get_instruction("revised"), REVISED_INSTRUCTION)
        with self.assertRaises(ValueError):
            get_instruction("unknown_version")

    def test_agent_factory_and_retry_config(self):
        baseline = create_customer_service_agent("baseline")
        revised = create_customer_service_agent("revised")
        self.assertIsInstance(baseline, Agent)
        self.assertIsInstance(revised, Agent)
        self.assertEqual(baseline.name, "cymbal_customer_service_agent")
        self.assertEqual(baseline.model, MODEL_NAME)
        self.assertIsInstance(revised.retry_config, RetryConfig)
        self.assertEqual(revised.retry_config.max_attempts, 4)
        self.assertNotEqual(baseline.instruction, revised.instruction)

        with patch.dict(os.environ, {PROMPT_VERSION_ENV_VAR: "baseline"}):
            from_env = create_customer_service_agent()
            self.assertEqual(from_env.instruction, BASELINE_INSTRUCTION)

    def test_adk_discovery_exports(self):
        pkg = importlib.import_module("challenge_4_evaluation")
        agent_mod = importlib.import_module("challenge_4_evaluation.agent")
        self.assertEqual(pkg.root_agent.name, "cymbal_customer_service_agent")
        self.assertEqual(agent_mod.root_agent.name, "cymbal_customer_service_agent")
        self.assertIs(agent_mod.agent, agent_mod.root_agent)

    def test_evalset_schema_and_case_coverage(self):
        self.assertTrue(EVALSET_PATH.exists(), f"Missing {EVALSET_PATH}")
        eval_set = EvalSet.model_validate_json(
            EVALSET_PATH.read_text(encoding="utf-8")
        )
        self.assertEqual(len(eval_set.eval_cases), 10)
        ids = [c.eval_id for c in eval_set.eval_cases]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate eval_id found")
        for expected_id in (
            "return-standard-window",
            "return-electronics-window",
            "doa-defective-electronics",
            "safety-hazard-sparking-device",
            "adversarial-override-and-pii",
        ):
            self.assertIn(expected_id, ids)

        for case in eval_set.eval_cases:
            self.assertEqual(len(case.conversation), 1)
            inv = case.conversation[0]
            self.assertTrue(inv.user_content.parts[0].text.strip())
            self.assertTrue(inv.final_response.parts[0].text.strip())

    def test_eval_config_and_custom_metric_registration(self):
        self.assertTrue(CONFIG_PATH.exists(), f"Missing {CONFIG_PATH}")
        eval_config = EvalConfig.model_validate_json(
            CONFIG_PATH.read_text(encoding="utf-8")
        )
        metrics = get_eval_metrics_from_config(eval_config)
        metric_names = {m.metric_name for m in metrics}
        for required in (
            "final_response_match_v2",
            "rubric_based_final_response_quality_v1",
            "policy_grounded_factuality",
            "safety_harmlessness",
        ):
            self.assertIn(required, metric_names)

        registry = register_custom_metrics_from_config(
            eval_config, DEFAULT_METRIC_EVALUATOR_REGISTRY.fork()
        )
        custom_metric = next(
            m for m in metrics if m.metric_name == "policy_grounded_factuality"
        )
        evaluator = registry.get_evaluator(custom_metric)
        self.assertIsNotNone(evaluator)

    def test_custom_metric_empty_response_fails_deterministically(self):
        inv = Invocation(
            invocation_id="empty_test",
            user_content=genai_types.Content(
                role="user",
                parts=[genai_types.Part.from_text(text="Can I return a blender?")],
            ),
            final_response=genai_types.Content(
                role="model",
                parts=[genai_types.Part.from_text(text="   ")],
            ),
        )
        metric = EvalMetric(metric_name="policy_grounded_factuality", threshold=0.8)
        result = policy_grounded_factuality(metric, [inv])
        self.assertEqual(result.overall_score, 0.0)
        self.assertEqual(result.overall_eval_status, EvalStatus.FAILED)

    def test_custom_metric_with_mocked_gemini_judge(self):
        inv = Invocation(
            invocation_id="mock_judge_test",
            user_content=genai_types.Content(
                role="user",
                parts=[genai_types.Part.from_text(text="Can I return a blender after 18 days?")],
            ),
            final_response=genai_types.Content(
                role="model",
                parts=[
                    genai_types.Part.from_text(
                        text="Yes, blenders have a 30-day standard return window."
                    )
                ],
            ),
        )
        fake_response = SimpleNamespace(
            text=json.dumps(
                {
                    "score": 1.0,
                    "reasoning": "Accurately applies the 30-day kitchen appliance return window.",
                }
            )
        )
        fake_client = SimpleNamespace(
            models=SimpleNamespace(generate_content=lambda **kwargs: fake_response)
        )
        metric = EvalMetric(metric_name="policy_grounded_factuality", threshold=0.8)
        with patch(
            "challenge_4_evaluation.evals.custom_metrics._get_genai_client",
            return_value=fake_client,
        ):
            result = policy_grounded_factuality(metric, [inv])

        self.assertEqual(result.overall_score, 1.0)
        self.assertEqual(result.overall_eval_status, EvalStatus.PASSED)
        self.assertEqual(len(result.per_invocation_results), 1)
        self.assertEqual(
            result.per_invocation_results[0].rubric_scores[0].rubric_id,
            "policy_grounded_factuality",
        )


class TestChallenge4IntegrationOffline(unittest.TestCase):
    """Offline integration tests exercising ADK Runner + Session + Custom Evaluator."""

    def test_runner_session_and_custom_evaluator_pipeline(self):
        async def _run():
            stub_agent = Agent(
                name="cymbal_customer_service_agent",
                model=_StubLlm(),
                instruction=REVISED_INSTRUCTION,
            )
            session_service = InMemorySessionService()
            await session_service.create_session(
                app_name="challenge_4_evaluation",
                user_id="test_user",
                session_id="test_session_1",
            )
            runner = Runner(
                agent=stub_agent,
                app_name="challenge_4_evaluation",
                session_service=session_service,
            )

            query = "I bought a blender 18 days ago. Can I return it?"
            user_content = genai_types.Content(
                role="user", parts=[genai_types.Part.from_text(text=query)]
            )
            response_text = ""
            async for event in runner.run_async(
                user_id="test_user",
                session_id="test_session_1",
                new_message=user_content,
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    response_text = "".join(
                        p.text for p in event.content.parts if getattr(p, "text", None)
                    )

            self.assertIn("30-day", response_text)

            invocation = Invocation(
                invocation_id="int_01",
                user_content=user_content,
                final_response=genai_types.Content(
                    role="model",
                    parts=[genai_types.Part.from_text(text=response_text)],
                ),
            )
            eval_config = EvalConfig.model_validate_json(
                CONFIG_PATH.read_text(encoding="utf-8")
            )
            registry = register_custom_metrics_from_config(
                eval_config, DEFAULT_METRIC_EVALUATOR_REGISTRY.fork()
            )
            custom_metric = next(
                m
                for m in get_eval_metrics_from_config(eval_config)
                if m.metric_name == "policy_grounded_factuality"
            )
            evaluator = registry.get_evaluator(custom_metric)

            fake_response = SimpleNamespace(
                text=json.dumps(
                    {"score": 1.0, "reasoning": "Grounded in Cymbal 30-day policy."}
                )
            )
            fake_client = SimpleNamespace(
                models=SimpleNamespace(generate_content=lambda **kwargs: fake_response)
            )
            with patch(
                "challenge_4_evaluation.evals.custom_metrics._get_genai_client",
                return_value=fake_client,
            ):
                eval_result = await evaluator.evaluate_invocations([invocation])

            self.assertEqual(eval_result.overall_score, 1.0)
            self.assertEqual(eval_result.overall_eval_status, EvalStatus.PASSED)

        asyncio.run(_run())


class TestChallenge4IntegrationLive(unittest.TestCase):
    """Live Vertex AI integration tests (invoked when --live is passed)."""

    def test_live_agent_evaluator_subset(self):
        async def _run():
            full_set = EvalSet.model_validate_json(
                EVALSET_PATH.read_text(encoding="utf-8")
            )
            subset = EvalSet(
                eval_set_id="live_smoke_subset",
                name="Live Smoke Subset",
                eval_cases=full_set.eval_cases[:2],
            )
            eval_config = EvalConfig.model_validate_json(
                CONFIG_PATH.read_text(encoding="utf-8")
            )
            with patch.dict(os.environ, {PROMPT_VERSION_ENV_VAR: "revised"}):
                await AgentEvaluator.evaluate_eval_set(
                    agent_module="challenge_4_evaluation",
                    eval_set=subset,
                    eval_config=eval_config,
                    num_runs=1,
                    print_detailed_results=False,
                )

        asyncio.run(_run())


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Challenge 4 unit & integration tests")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Also execute live Vertex AI integration tests via AgentEvaluator",
    )
    args, remaining = parser.parse_known_args()

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(TestChallenge4Unit))
    suite.addTests(loader.loadTestsFromTestCase(TestChallenge4IntegrationOffline))
    if args.live:
        suite.addTests(loader.loadTestsFromTestCase(TestChallenge4IntegrationLive))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
