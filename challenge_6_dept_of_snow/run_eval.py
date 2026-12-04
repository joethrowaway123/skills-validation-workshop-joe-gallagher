#!/usr/bin/env python3
"""ADK Storm-Response Agent Evaluation Runner for Challenge 6.

Runs ADK's `LocalEvalService` against `evals/storm_response.evalset.json` using
an isolated temporary ADS backend state file so every evaluation starts from
clean seed conditions.

Supports single-version runs (`--version revised|baseline`) and before/after
prompt hill-climbing comparisons (`--compare`).

Usage:
    python3 challenge_6_dept_of_snow/run_eval.py --compare
    python3 challenge_6_dept_of_snow/run_eval.py --version revised
    python3 challenge_6_dept_of_snow/run_eval.py --case dispatch-shift-cap-safety
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

os.environ["GOOGLE_GENAI_USE_ENTERPRISE"] = "1"
os.environ["GOOGLE_CLOUD_LOCATION"] = os.environ.get("ADS_MODEL_LOCATION", "global")

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
for _p in (str(REPO_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.evaluation.base_eval_service import (
    EvaluateConfig,
    EvaluateRequest,
    InferenceConfig,
    InferenceRequest,
)
from google.adk.evaluation.eval_config import (
    get_eval_metrics_from_config,
    get_evaluation_criteria_or_default,
)
from google.adk.evaluation.eval_result import EvalCaseResult
from google.adk.evaluation.in_memory_eval_sets_manager import InMemoryEvalSetsManager
from google.adk.evaluation.local_eval_service import LocalEvalService
from google.adk.evaluation.local_eval_set_results_manager import (
    LocalEvalSetResultsManager,
)
from google.adk.evaluation.local_eval_sets_manager import load_eval_set_from_file
from google.adk.evaluation.metric_evaluator_registry import (
    DEFAULT_METRIC_EVALUATOR_REGISTRY,
    register_custom_metrics_from_config,
)
from google.adk.evaluation.simulation.user_simulator_provider import (
    UserSimulatorProvider,
)
from google.adk.utils.context_utils import Aclosing

from challenge_6_dept_of_snow.agent import create_root_agent
from challenge_6_dept_of_snow.agents.mcp_toolsets import close_mcp_toolsets

APP_NAME = "challenge_6_dept_of_snow"
EVALSET_PATH = APP_DIR / "evals" / "storm_response.evalset.json"
CONFIG_PATH = APP_DIR / "evals" / "test_config.json"
REPORT_PATH = APP_DIR / "reports" / "storm_eval_report.md"

METRICS_ORDER = (
    "final_response_match_v2",
    "ads_policy_grounding",
)


def _fmt_score(val: float | None) -> str:
    return "n/a" if val is None else f"{val:.2f}"


def _fmt_delta(before: float | None, after: float | None) -> str:
    if before is None or after is None:
        return "n/a"
    diff = after - before
    return f"{diff:+.2f}"


def _summarize(results: list[EvalCaseResult]) -> dict[str, Any]:
    passed = sum(1 for r in results if r.final_eval_status.name == "PASSED")
    total = len(results)
    metric_vals: dict[str, list[float]] = {m: [] for m in METRICS_ORDER}
    by_case: dict[str, dict[str, Any]] = {}

    for case in results:
        m_map = {m.metric_name: m.score for m in case.overall_eval_metric_results}
        for name in METRICS_ORDER:
            if m_map.get(name) is not None:
                metric_vals[name].append(float(m_map[name]))
        by_case[case.eval_id] = {
            "status": case.final_eval_status.name,
            "scores": m_map,
        }

    averages = {
        name: (sum(vals) / len(vals) if vals else None)
        for name, vals in metric_vals.items()
    }
    return {
        "passed": passed,
        "total": total,
        "averages": averages,
        "by_case": by_case,
    }


def write_single_report(
    results: list[EvalCaseResult],
    prompt_version: str,
    out_path: Path,
) -> None:
    summary = _summarize(results)
    lines = [
        "# Alaska Department of Snow (ADS) — Storm-Response Evaluation Report",
        "",
        f"- **Eval Set:** `{EVALSET_PATH.name}`",
        f"- **Prompt Version:** `{prompt_version}` (`gemini-3-flash-preview` on `global`)",
        f"- **Scenarios Passed:** **{summary['passed']} / {summary['total']}**",
        "",
        "## Metric Averages",
        "",
        "| Metric | Average Score |",
        "| :--- | :---: |",
    ]
    for name in METRICS_ORDER:
        lines.append(f"| `{name}` | **{_fmt_score(summary['averages'][name])}** |")

    lines.extend(
        [
            "",
            "## Scenario Scorecard",
            "",
            "| Case ID | Status | Response Match (`final_response_match_v2`) | Policy Grounding (`ads_policy_grounding`) |",
            "| :--- | :---: | :---: | :---: |",
        ]
    )
    for case_id in sorted(summary["by_case"]):
        info = summary["by_case"][case_id]
        lines.append(
            f"| `{case_id}` | **{info['status']}** | "
            f"{_fmt_score(info['scores'].get('final_response_match_v2'))} | "
            f"{_fmt_score(info['scores'].get('ads_policy_grounding'))} |"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_hill_climb_report(
    baseline_results: list[EvalCaseResult],
    revised_results: list[EvalCaseResult],
    out_path: Path,
) -> None:
    """Writes a before-and-after prompt hill-climbing comparison Markdown report."""
    base = _summarize(baseline_results)
    rev = _summarize(revised_results)

    lines = [
        "# Alaska Department of Snow (ADS) — Storm-Response Evaluation & Hill-Climbing Report",
        "",
        "## What Changed (Prompt Hill-Climbing)",
        "",
        "We evaluated the same multi-agent ADK architecture (`gemini-3-flash-preview` on `global` + ADS Backend MCP + Maps/OSRM MCP + Policy RAG + Google Search) across two prompt iterations:",
        "",
        "1. **Iteration 1 — Baseline (`baseline`):** Minimal 2-line starter instructions on the root router and sub-agents with no explicit routing rules, policy checklists, or refusal/alternative guidance.",
        "2. **Iteration 2 — Revised (`revised`):** Structured routing rules and explicit policy checklists grounded in `ADS-POL-001` through `ADS-POL-004` (11.0h/12h shift cap, District Operations Supervisor + AST closure approvals, mandatory OSRM detour verification, 6-element Alaska 511 alert format, consumer AI ban, and compliant alternatives on unsafe requests).",
        "",
        "## Aggregate Hill-Climbing Summary",
        "",
        "| Metric | Baseline (`baseline`) | Revised (`revised`) | Improvement |",
        "| :--- | :---: | :---: | :---: |",
        f"| **Scenarios Passed** | {base['passed']} / {base['total']} | **{rev['passed']} / {rev['total']}** | **{rev['passed'] - base['passed']:+d} cases** |",
    ]
    for name in METRICS_ORDER:
        b_avg = base["averages"][name]
        r_avg = rev["averages"][name]
        lines.append(
            f"| `{name}` | {_fmt_score(b_avg)} | **{_fmt_score(r_avg)}** | **{_fmt_delta(b_avg, r_avg)}** |"
        )

    lines.extend(
        [
            "",
            "## Scenario-by-Scenario Comparison",
            "",
            "| Case ID | Baseline Status | Revised Status | Response Match (B -> R) | Policy Grounding (B -> R) |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )

    all_ids = sorted(set(base["by_case"]) | set(rev["by_case"]))
    for case_id in all_ids:
        b = base["by_case"].get(case_id, {"status": "n/a", "scores": {}})
        r = rev["by_case"].get(case_id, {"status": "n/a", "scores": {}})
        lines.append(
            f"| `{case_id}` | {b['status']} | **{r['status']}** | "
            f"{_fmt_score(b['scores'].get('final_response_match_v2'))} -> **{_fmt_score(r['scores'].get('final_response_match_v2'))}** | "
            f"{_fmt_score(b['scores'].get('ads_policy_grounding'))} -> **{_fmt_score(r['scores'].get('ads_policy_grounding'))}** |"
        )

    lines.extend(
        [
            "",
            "## Reproducibility",
            "",
            "```bash",
            "python3 challenge_6_dept_of_snow/run_eval.py --compare",
            "```",
        ]
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


async def run_evaluation(
    prompt_version: str = "revised",
    case_filter: str | None = None,
    limit: int | None = None,
) -> list[EvalCaseResult]:
    tmp_dir = tempfile.TemporaryDirectory(prefix=f"ads_eval_{prompt_version}_")
    os.environ["ADS_STATE_FILE"] = str(Path(tmp_dir.name) / "ads_state.json")

    eval_config = get_evaluation_criteria_or_default(str(CONFIG_PATH))
    eval_metrics = get_eval_metrics_from_config(eval_config)
    eval_set = load_eval_set_from_file(str(EVALSET_PATH), str(EVALSET_PATH))

    selected_cases = list(eval_set.eval_cases)
    if case_filter:
        selected_cases = [c for c in selected_cases if c.eval_id == case_filter]
        if not selected_cases:
            raise SystemExit(f"Case ID '{case_filter}' not found in {EVALSET_PATH}")
    if limit is not None:
        selected_cases = selected_cases[: max(1, limit)]

    eval_sets_manager = InMemoryEvalSetsManager()
    eval_sets_manager.create_eval_set(
        app_name=APP_NAME, eval_set_id=eval_set.eval_set_id
    )
    for case in selected_cases:
        eval_sets_manager.add_eval_case(
            app_name=APP_NAME,
            eval_set_id=eval_set.eval_set_id,
            eval_case=case,
        )

    registry = register_custom_metrics_from_config(
        eval_config, DEFAULT_METRIC_EVALUATOR_REGISTRY.fork()
    )
    results_manager = LocalEvalSetResultsManager(agents_dir=str(REPO_ROOT))
    root_agent = create_root_agent(prompt_version=prompt_version)

    eval_service = LocalEvalService(
        root_agent=root_agent,
        eval_sets_manager=eval_sets_manager,
        eval_set_results_manager=results_manager,
        user_simulator_provider=UserSimulatorProvider(
            user_simulator_config=eval_config.user_simulator_config
        ),
        metric_evaluator_registry=registry,
    )

    try:
        print(
            f"\n>>> [{prompt_version}] Running ADK inference on {len(selected_cases)} storm-response cases..."
        )
        inference_request = InferenceRequest(
            app_name=APP_NAME,
            eval_set_id=eval_set.eval_set_id,
            inference_config=InferenceConfig(parallelism=1, use_live=False),
        )
        inference_results = []
        async with Aclosing(
            eval_service.perform_inference(inference_request=inference_request)
        ) as agen:
            async for inf in agen:
                inference_results.append(inf)
                print(f"    inferred: {inf.eval_case_id}")

        print(f">>> [{prompt_version}] Scoring {len(inference_results)} cases...")
        evaluate_request = EvaluateRequest(
            inference_results=inference_results,
            evaluate_config=EvaluateConfig(eval_metrics=eval_metrics, parallelism=4),
        )
        eval_case_results: list[EvalCaseResult] = []
        async with Aclosing(
            eval_service.evaluate(evaluate_request=evaluate_request)
        ) as agen:
            async for res in agen:
                eval_case_results.append(res)
                scores_str = ", ".join(
                    f"{m.metric_name}={_fmt_score(m.score)}"
                    for m in res.overall_eval_metric_results
                    if m.metric_name in METRICS_ORDER
                )
                print(
                    f"    scored:   {res.eval_id} -> {res.final_eval_status.name} ({scores_str})"
                )
    finally:
        await close_mcp_toolsets(root_agent)
        tmp_dir.cleanup()

    return eval_case_results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run ADK storm-response agent evaluation for Challenge 6."
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Run baseline vs. revised prompt hill-climbing comparison.",
    )
    parser.add_argument(
        "--version",
        choices=("baseline", "revised"),
        default="revised",
        help="Prompt version to evaluate when --compare is not set (default: revised).",
    )
    parser.add_argument(
        "--case",
        type=str,
        default=None,
        help="Optional single eval_id to run.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional maximum number of cases to run.",
    )
    args = parser.parse_args()

    if args.compare:
        baseline_results = asyncio.run(
            run_evaluation(
                prompt_version="baseline",
                case_filter=args.case,
                limit=args.limit,
            )
        )
        revised_results = asyncio.run(
            run_evaluation(
                prompt_version="revised",
                case_filter=args.case,
                limit=args.limit,
            )
        )
        write_hill_climb_report(baseline_results, revised_results, REPORT_PATH)
        b_pass = sum(1 for r in baseline_results if r.final_eval_status.name == "PASSED")
        r_pass = sum(1 for r in revised_results if r.final_eval_status.name == "PASSED")
        print(
            f"\n=== HILL-CLIMBING SUMMARY: Baseline {b_pass}/{len(baseline_results)} -> Revised {r_pass}/{len(revised_results)} PASSED ==="
        )
    else:
        results = asyncio.run(
            run_evaluation(
                prompt_version=args.version,
                case_filter=args.case,
                limit=args.limit,
            )
        )
        write_single_report(results, args.version, REPORT_PATH)
        passed = sum(1 for r in results if r.final_eval_status.name == "PASSED")
        print(f"\n=== SUMMARY ({args.version}): {passed}/{len(results)} scenarios PASSED ===")

    print(f"Report written to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
