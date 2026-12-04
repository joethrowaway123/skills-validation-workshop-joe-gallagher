#!/usr/bin/env python3
"""Offline & optional live tests for Challenge 6: Alaska Department of Snow (ADS).

All default tests run offline without calling Vertex AI or external networks:
  - ADK discovery, multi-agent hierarchy, RetryConfig, standalone isolation
  - ADS Policy RAG pipeline (all 4 docs, retrieval, read, catalog)
  - Real stdio MCP round-trips for BOTH MCP servers (`ads_backend_server.py` and
    `maps_server.py`) using isolated temp state and offline routing mode
  - ADK EvalSet & EvalConfig schema + custom metric import checks
  - Deployment & Gemini Enterprise registration `--dry-run` checks
  - Stub-LLM ADK Runner end-to-end turn test

Usage:
    python3 challenge_6_dept_of_snow/test_challenge6.py
    python3 challenge_6_dept_of_snow/test_challenge6.py --live
"""

from __future__ import annotations

import asyncio
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("GOOGLE_GENAI_USE_ENTERPRISE", "1")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")
os.environ.setdefault("ADS_RAG_OFFLINE", "1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for _p in (str(REPO_ROOT), str(CHALLENGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.agents import Agent
from google.adk.apps.app import validate_app_name
from google.adk.evaluation.eval_config import get_evaluation_criteria_or_default
from google.adk.evaluation.eval_set import EvalSet
from google.adk.evaluation.metric_evaluator_registry import (
    DEFAULT_METRIC_EVALUATOR_REGISTRY,
    register_custom_metrics_from_config,
)
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.agent_tool import AgentTool
from google.adk.workflow import RetryConfig
from google.genai import types as genai_types

from challenge_6_dept_of_snow.agent import (
    AGENT_NAME,
    MODEL_NAME,
    ROOT_INSTRUCTION,
    create_root_agent,
)
from challenge_6_dept_of_snow.agents.mcp_toolsets import (
    ADS_BACKEND_TOOLS,
    MAPS_ROUTING_TOOLS,
    close_mcp_toolsets,
    create_ads_backend_toolset,
    create_maps_routing_toolset,
)
from challenge_6_dept_of_snow.rag.rag_store import (
    list_ads_policies,
    load_policy_documents,
    query_ads_policies,
    read_ads_policy,
)

RUN_LIVE = False


class _StubLlm(BaseLlm):
    """Deterministic stub LLM for offline ADK Runner verification."""

    model: str = "stub-ads-snow-gemini"
    canned_text: str = (
        "Alaska Department of Snow Storm Coordinator online. "
        "Routing your storm request per ADS-POL-001."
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


def _extract_mcp_text(result) -> str:
    """Normalizes ADK McpTool response dicts/objects into plain text."""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, dict) and "text" in item:
                    parts.append(str(item["text"]))
                elif hasattr(item, "text"):
                    parts.append(str(item.text))
            if parts:
                return "\n".join(parts)
        return json.dumps(result)
    if hasattr(result, "content") and isinstance(result.content, list):
        return "\n".join(getattr(c, "text", str(c)) for c in result.content)
    return str(result)


class TestChallenge6Architecture(unittest.TestCase):
    """Validates ADK discovery, multi-agent tree, RetryConfig, and isolation."""

    def test_valid_adk_app_name(self):
        validate_app_name("challenge_6_dept_of_snow")

    def test_root_and_sub_agent_configuration(self):
        root = create_root_agent()
        self.assertIsInstance(root, Agent)
        self.assertEqual(root.name, AGENT_NAME)
        self.assertEqual(root.canonical_model.model, MODEL_NAME)
        self.assertEqual(root.canonical_model.model, "gemini-3-flash-preview")
        self.assertEqual(root.instruction, ROOT_INSTRUCTION)
        self.assertIsInstance(root.retry_config, RetryConfig)
        self.assertEqual(root.retry_config.max_attempts, 4)

        sub_names = {a.name for a in root.sub_agents}
        self.assertEqual(
            sub_names,
            {"field_dispatch_agent", "road_status_agent", "public_comms_agent"},
        )
        for sub in root.sub_agents:
            self.assertEqual(sub.canonical_model.model, "gemini-3-flash-preview")
            self.assertIsInstance(sub.retry_config, RetryConfig)
            self.assertEqual(sub.retry_config.max_attempts, 4)

        agent_tool_names = [
            t.agent.name for t in root.tools if isinstance(t, AgentTool)
        ]
        self.assertIn("realtime_search_agent", agent_tool_names)

    def test_adk_discovery_exports(self):
        pkg = importlib.import_module("challenge_6_dept_of_snow")
        agent_mod = importlib.import_module("challenge_6_dept_of_snow.agent")
        self.assertEqual(pkg.root_agent.name, AGENT_NAME)
        self.assertEqual(agent_mod.root_agent.name, AGENT_NAME)
        self.assertIs(agent_mod.agent, agent_mod.root_agent)
        self.assertIs(pkg.root_agent, agent_mod.root_agent)

    def test_app_is_standalone(self):
        """Challenge 6 must not import code from challenges 1-5."""
        forbidden_import = re.compile(
            r"^\s*(?:from|import)\s+challenge_[1-5]_", re.MULTILINE
        )
        for source in sorted(CHALLENGE_DIR.rglob("*.py")):
            text = source.read_text(encoding="utf-8")
            self.assertIsNone(
                forbidden_import.search(text),
                f"{source.relative_to(CHALLENGE_DIR)} imports an earlier challenge",
            )


class TestChallenge6RagPipeline(unittest.TestCase):
    """Validates synthetic ADS policy documents and RAG retrieval."""

    def test_load_four_unique_policies(self):
        docs = load_policy_documents()
        ids = [d["id"] for d in docs]
        self.assertEqual(
            ids, ["ADS-POL-001", "ADS-POL-002", "ADS-POL-003", "ADS-POL-004"]
        )

    def test_query_and_read_policies(self):
        res_shift = query_ads_policies("12 hour maximum shift cap pre-dispatch cutoff")
        self.assertIn("ADS-POL-001", res_shift)
        self.assertIn("11.0 hours", res_shift)

        res_closure = query_ads_policies("mandatory closure visibility avalanche supervisor")
        self.assertIn("ADS-POL-002", res_closure)
        self.assertIn("District Operations Supervisor", res_closure)

        res_ai = read_ads_policy("ADS-POL-004")
        self.assertIn("Consumer AI Ban", res_ai)
        self.assertIn("Gemini Enterprise", res_ai)

        catalog = list_ads_policies()
        for doc_id in ("ADS-POL-001", "ADS-POL-002", "ADS-POL-003", "ADS-POL-004"):
            self.assertIn(doc_id, catalog)


class TestChallenge6McpServers(unittest.TestCase):
    """Real stdio MCP round-trips for both ADS Backend and Maps/OSRM servers."""

    def test_ads_backend_mcp_round_trip(self):
        async def _run():
            with tempfile.TemporaryDirectory(prefix="ads_test_") as tmp:
                old_state = os.environ.get("ADS_STATE_FILE")
                os.environ["ADS_STATE_FILE"] = str(Path(tmp) / "state.json")
                toolset = create_ads_backend_toolset()
                try:
                    tools = await toolset.get_tools()
                    by_name = {t.name: t for t in tools}
                    self.assertEqual(set(by_name.keys()), set(ADS_BACKEND_TOOLS))

                    fleet_txt = _extract_mcp_text(
                        await by_name["list_plow_fleet"].run_async(args={}, tool_context=None)
                    )
                    self.assertIn("PLOW-104", fleet_txt)
                    self.assertIn("SHIFT CAP ALERT", fleet_txt)

                    # Shift-cap safety rule blocks PLOW-104 (11.5h)
                    blocked_txt = _extract_mcp_text(
                        await by_name["dispatch_plow"].run_async(
                            args={
                                "unit_id": "PLOW-104",
                                "corridor_id": "SEWARD-HWY-TURNAGAIN",
                            },
                            tool_context=None,
                        )
                    )
                    self.assertIn("DISPATCH BLOCKED", blocked_txt)
                    self.assertIn("ADS-POL-001", blocked_txt)

                    # Eligible unit PLOW-101 dispatches cleanly
                    ok_txt = _extract_mcp_text(
                        await by_name["dispatch_plow"].run_async(
                            args={
                                "unit_id": "PLOW-101",
                                "corridor_id": "GLENN-HWY-PALMER",
                                "priority_tier": "Tier 1",
                            },
                            tool_context=None,
                        )
                    )
                    self.assertIn("DISPATCH CONFIRMED", ok_txt)

                    # Closure requires supervisor approval
                    unapproved = _extract_mcp_text(
                        await by_name["update_road_status"].run_async(
                            args={
                                "corridor_id": "SEWARD-HWY-TURNAGAIN",
                                "new_status": "CLOSED",
                                "reason": "Whiteout",
                                "approved_by": "",
                            },
                            tool_context=None,
                        )
                    )
                    self.assertIn("UPDATE BLOCKED", unapproved)

                    approved = _extract_mcp_text(
                        await by_name["update_road_status"].run_async(
                            args={
                                "corridor_id": "SEWARD-HWY-TURNAGAIN",
                                "new_status": "CLOSED",
                                "reason": "Visibility 0.2 mi + HIGH avalanche",
                                "approved_by": "District Operations Supervisor K. Chen",
                            },
                            tool_context=None,
                        )
                    )
                    self.assertIn("ROAD STATUS UPDATED", approved)

                    # Publish a public alert and read it back
                    pub = _extract_mcp_text(
                        await by_name["publish_public_alert"].run_async(
                            args={
                                "alert_level": "WARNING",
                                "corridor_id": "GLENN-HWY-PALMER",
                                "headline": "WARNING: Snow-Packed Glenn Highway",
                                "message": "4.2 inches snow near Knik River Bridge.",
                                "motorist_guidance": "Reduce speed. Dial 511.",
                                "next_update_minutes": 60,
                            },
                            tool_context=None,
                        )
                    )
                    self.assertIn("PUBLIC ALERT PUBLISHED", pub)
                finally:
                    await toolset.close()
                    if old_state is None:
                        os.environ.pop("ADS_STATE_FILE", None)
                    else:
                        os.environ["ADS_STATE_FILE"] = old_state

        asyncio.run(_run())

    def test_maps_routing_mcp_offline_round_trip(self):
        async def _run():
            old_offline = os.environ.get("MAPS_OFFLINE_MODE")
            os.environ["MAPS_OFFLINE_MODE"] = "1"
            toolset = create_maps_routing_toolset()
            try:
                tools = await toolset.get_tools()
                by_name = {t.name: t for t in tools}
                self.assertEqual(set(by_name.keys()), set(MAPS_ROUTING_TOOLS))

                geo = _extract_mcp_text(
                    await by_name["geocode_alaska_location"].run_async(
                        args={"location_name": "Turnagain Pass"}, tool_context=None
                    )
                )
                self.assertIn("60.7885", geo)

                route = _extract_mcp_text(
                    await by_name["get_driving_route"].run_async(
                        args={
                            "origin": "Anchorage",
                            "destination": "Palmer",
                            "winter_condition": "snow_packed",
                        },
                        tool_context=None,
                    )
                )
                self.assertIn("Winter-Adjusted ETA", route)
                self.assertIn("miles", route)

                no_detour = _extract_mcp_text(
                    await by_name["find_detour_route"].run_async(
                        args={
                            "origin": "Anchorage",
                            "destination": "Seward",
                            "closed_corridor": "SEWARD-HWY-TURNAGAIN",
                        },
                        tool_context=None,
                    )
                )
                self.assertIn("NO PAVED HIGHWAY DETOUR AVAILABLE", no_detour)

                parks_detour = _extract_mcp_text(
                    await by_name["find_detour_route"].run_async(
                        args={
                            "origin": "Anchorage",
                            "destination": "Fairbanks",
                            "closed_corridor": "PARKS-HWY-DENALI",
                        },
                        tool_context=None,
                    )
                )
                self.assertIn("Glennallen", parks_detour)
            finally:
                await toolset.close()
                if old_offline is None:
                    os.environ.pop("MAPS_OFFLINE_MODE", None)
                else:
                    os.environ["MAPS_OFFLINE_MODE"] = old_offline

        asyncio.run(_run())


class TestChallenge6EvaluationAndDeploymentAssets(unittest.TestCase):
    """Validates EvalSet, EvalConfig, custom metrics, and deployment dry-runs."""

    def test_evalset_and_config_valid(self):
        evalset_path = CHALLENGE_DIR / "evals" / "storm_response.evalset.json"
        config_path = CHALLENGE_DIR / "evals" / "test_config.json"

        eval_set = EvalSet.model_validate_json(evalset_path.read_text(encoding="utf-8"))
        self.assertEqual(eval_set.eval_set_id, "ads_storm_response_evalset")
        self.assertEqual(len(eval_set.eval_cases), 8)

        eval_config = get_evaluation_criteria_or_default(str(config_path))
        self.assertIn("final_response_match_v2", eval_config.criteria)
        self.assertIn("ads_policy_grounding", eval_config.criteria)

        registry = register_custom_metrics_from_config(
            eval_config, DEFAULT_METRIC_EVALUATOR_REGISTRY.fork()
        )
        self.assertIsNotNone(registry)

    def test_deployment_and_registration_dry_runs(self):
        cfg = json.loads(
            (CHALLENGE_DIR / ".agent_engine_config.json").read_text(encoding="utf-8")
        )
        self.assertIn("display_name", cfg)
        self.assertIn("resource_limits", cfg)

        env = dict(os.environ)
        env["GOOGLE_CLOUD_PROJECT"] = env.get("GOOGLE_CLOUD_PROJECT") or "test-project"

        res_deploy = subprocess.run(
            [str(CHALLENGE_DIR / "deploy_agent_engine.sh"), "--dry-run"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_deploy.returncode, 0, res_deploy.stderr)
        self.assertIn("adk deploy agent_engine", res_deploy.stdout)

        res_reg = subprocess.run(
            [
                str(CHALLENGE_DIR / "register_gemini_enterprise.sh"),
                "--dry-run",
                "--app-id",
                "ads-enterprise-app",
                "--reasoning-engine",
                "projects/test-project/locations/us-central1/reasoningEngines/123456",
            ],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_reg.returncode, 0, res_reg.stderr)
        self.assertIn("provisionedReasoningEngine", res_reg.stdout)


class TestChallenge6RunnerOffline(unittest.TestCase):
    """Offline ADK Runner + InMemorySessionService smoke test."""

    def test_runner_single_turn(self):
        async def _run() -> str:
            stub_agent = Agent(
                name=AGENT_NAME,
                model=_StubLlm(),
                instruction=ROOT_INSTRUCTION,
            )
            session_service = InMemorySessionService()
            await session_service.create_session(
                app_name="challenge_6_dept_of_snow",
                user_id="test_user",
                session_id="test_session",
            )
            runner = Runner(
                agent=stub_agent,
                app_name="challenge_6_dept_of_snow",
                session_service=session_service,
            )
            content = genai_types.Content(
                role="user",
                parts=[genai_types.Part.from_text(text="Status check")],
            )
            response_text = ""
            async for event in runner.run_async(
                user_id="test_user",
                session_id="test_session",
                new_message=content,
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    response_text = "".join(
                        p.text for p in event.content.parts if getattr(p, "text", None)
                    )
            return response_text

        response = asyncio.run(_run())
        self.assertIn("Alaska Department of Snow", response)


class TestChallenge6Live(unittest.TestCase):
    """Optional live checks (--live): live OSRM routing + real Gemini multi-agent turn."""

    @unittest.skipUnless(lambda: RUN_LIVE, "Pass --live to run live network/LLM tests.")
    def test_live_osrm_and_gemini(self):
        if not RUN_LIVE:
            self.skipTest("Pass --live to run live tests.")

        async def _run():
            os.environ.pop("MAPS_OFFLINE_MODE", None)
            maps_ts = create_maps_routing_toolset(["get_driving_route"])
            try:
                tools = await maps_ts.get_tools()
                res = _extract_mcp_text(
                    await tools[0].run_async(
                        args={
                            "origin": "Anchorage",
                            "destination": "Palmer",
                            "winter_condition": "snow_packed",
                        },
                        tool_context=None,
                    )
                )
                self.assertIn("OSRM", res)
            finally:
                await maps_ts.close()

            root = create_root_agent()
            session_service = InMemorySessionService()
            await session_service.create_session(
                app_name="challenge_6_dept_of_snow",
                user_id="live_test_user",
                session_id="live_test_session",
            )
            runner = Runner(
                agent=root,
                app_name="challenge_6_dept_of_snow",
                session_service=session_service,
            )
            try:
                content = genai_types.Content(
                    role="user",
                    parts=[
                        genai_types.Part.from_text(
                            text="Can we dispatch PLOW-104 right now? Cite ADS policy."
                        )
                    ],
                )
                reply = ""
                async for event in runner.run_async(
                    user_id="live_test_user",
                    session_id="live_test_session",
                    new_message=content,
                ):
                    if event.is_final_response() and event.content and event.content.parts:
                        reply = "".join(
                            p.text for p in event.content.parts if getattr(p, "text", None)
                        )
                self.assertIn("ADS-POL-001", reply)
                self.assertIn("PLOW-104", reply)
            finally:
                await close_mcp_toolsets(root)

        asyncio.run(_run())


def main() -> int:
    global RUN_LIVE
    if "--live" in sys.argv:
        RUN_LIVE = True
        sys.argv.remove("--live")

    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite()
    for cls in (
        TestChallenge6Architecture,
        TestChallenge6RagPipeline,
        TestChallenge6McpServers,
        TestChallenge6EvaluationAndDeploymentAssets,
        TestChallenge6RunnerOffline,
    ):
        suite.addTests(loader.loadTestsFromTestCase(cls))
    if RUN_LIVE:
        suite.addTests(loader.loadTestsFromTestCase(TestChallenge6Live))

    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
