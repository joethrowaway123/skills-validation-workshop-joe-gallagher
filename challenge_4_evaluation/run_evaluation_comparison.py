#!/usr/bin/env python3
"""Reproducible ADK Evaluation Runner & Report Generator for Challenge 4.

Runs `adk eval` (or loads existing `.evalset_result.json` history) for both the
`baseline` and `revised` prompts, prints a side-by-side comparison table, and
writes Markdown evaluation reports under `challenge_4_evaluation/reports/`.

Usage:
    # Run both baseline and revised evaluations via `adk eval` CLI:
    python3 challenge_4_evaluation/run_evaluation_comparison.py

    # Regenerate reports from the two most recent saved `.evalset_result.json` runs:
    python3 challenge_4_evaluation/run_evaluation_comparison.py --from-history
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

CHALLENGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CHALLENGE_DIR.parent
for _p in (str(REPO_ROOT), str(CHALLENGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from google.adk.evaluation._eval_set_results_manager_utils import (
    parse_eval_set_result_json,
)
from google.adk.evaluation.eval_result import EvalSetResult

EVALSET_PATH = CHALLENGE_DIR / "evals" / "cymbal_customer_service.evalset.json"
CONFIG_PATH = CHALLENGE_DIR / "evals" / "test_config.json"
HISTORY_DIR = CHALLENGE_DIR / ".adk" / "eval_history"
REPORTS_DIR = CHALLENGE_DIR / "reports"

PRIMARY_METRICS = (
    "final_response_match_v2",
    "rubric_based_final_response_quality_v1",
    "safety_v1",
    "policy_grounded_factuality",
)


def _list_history_files() -> list[Path]:
    if not HISTORY_DIR.exists():
        return []
    return sorted(
        HISTORY_DIR.glob("*.evalset_result.json"),
        key=lambda p: p.stat().st_mtime,
    )


def run_adk_eval(prompt_version: str, log_path: Path) -> EvalSetResult:
    """Invokes `adk eval` for the given prompt version and loads the saved result."""
    before = set(_list_history_files())
    env = os.environ.copy()
    env["CYMBAL_AGENT_PROMPT_VERSION"] = prompt_version
    env.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
    env.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
    env.setdefault("GOOGLE_CLOUD_LOCATION", "us-central1")

    cmd = [
        "adk",
        "eval",
        str(CHALLENGE_DIR),
        str(EVALSET_PATH),
        f"--config_file_path={CONFIG_PATH}",
        "--print_detailed_results",
    ]
    print(f"\n>>> Running `adk eval` ({prompt_version})...")
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        proc.stdout + ("\n[STDERR]\n" + proc.stderr if proc.stderr else ""),
        encoding="utf-8",
    )
    print(f"    adk eval exit_code={proc.returncode}, log={log_path}")

    after = _list_history_files()
    new_files = [p for p in after if p not in before]
    if not new_files:
        raise RuntimeError(
            f"No .evalset_result.json generated for {prompt_version}. Check {log_path}"
        )
    latest = new_files[-1]
    return parse_eval_set_result_json(latest.read_text(encoding="utf-8"))


def summarize_eval_set_result(result: EvalSetResult) -> dict[str, Any]:
    """Extracts per-case and aggregate scores from an ADK EvalSetResult."""
    cases_passed = 0
    cases_failed = 0
    metric_scores: dict[str, list[float]] = {m: [] for m in PRIMARY_METRICS}
    metric_not_eval: dict[str, int] = {m: 0 for m in PRIMARY_METRICS}
    per_case: dict[str, dict[str, Any]] = {}

    for case in result.eval_case_results:
        status = case.final_eval_status.name
        if status == "PASSED":
            cases_passed += 1
        else:
            cases_failed += 1

        case_metrics: dict[str, dict[str, Any]] = {}
        for m in case.overall_eval_metric_results:
            case_metrics[m.metric_name] = {
                "score": m.score,
                "status": m.eval_status.name,
                "threshold": m.threshold,
                "rubric_scores": [
                    {
                        "rubric_id": rs.rubric_id,
                        "score": rs.score,
                        "rationale": rs.rationale,
                    }
                    for rs in (m.details.rubric_scores or [])
                ]
                if m.details
                else [],
            }
            if m.metric_name in metric_scores:
                if m.score is not None:
                    metric_scores[m.metric_name].append(float(m.score))
                else:
                    metric_not_eval[m.metric_name] += 1

        actual_text = ""
        prompt_text = ""
        if case.eval_metric_result_per_invocation:
            inv0 = case.eval_metric_result_per_invocation[0].actual_invocation
            if inv0.user_content and inv0.user_content.parts:
                prompt_text = "".join(
                    p.text for p in inv0.user_content.parts if getattr(p, "text", None)
                )
            if inv0.final_response and inv0.final_response.parts:
                actual_text = "".join(
                    p.text
                    for p in inv0.final_response.parts
                    if getattr(p, "text", None)
                )

        per_case[case.eval_id] = {
            "status": status,
            "prompt": prompt_text,
            "actual_response": actual_text,
            "metrics": case_metrics,
        }

    averages = {
        m: (sum(vals) / len(vals) if vals else None)
        for m, vals in metric_scores.items()
    }
    return {
        "eval_set_id": result.eval_set_id,
        "cases_passed": cases_passed,
        "cases_failed": cases_failed,
        "total_cases": cases_passed + cases_failed,
        "averages": averages,
        "not_evaluated": metric_not_eval,
        "per_case": per_case,
    }


def _fmt_score(val: float | None) -> str:
    return "n/a" if val is None else f"{val:.3f}"


def write_baseline_report(summary: dict[str, Any], out_path: Path) -> None:
    lines = [
        "# Challenge 4 — Baseline Evaluation Report",
        "",
        f"**Eval Set:** `{summary['eval_set_id']}`  ",
        f"**Agent:** `challenge_4_evaluation` (`CYMBAL_AGENT_PROMPT_VERSION=baseline`)  ",
        f"**Overall Cases Passed:** {summary['cases_passed']} / {summary['total_cases']}",
        "",
        "## Aggregate Metric Scores (Baseline)",
        "",
        "| Metric | Mean Score | Not Evaluated |",
        "| :--- | :---: | :---: |",
    ]
    for m in PRIMARY_METRICS:
        lines.append(
            f"| `{m}` | {_fmt_score(summary['averages'][m])} | {summary['not_evaluated'][m]} |"
        )
    lines.extend(["", "## Per-Case Breakdown", ""])
    lines.append(
        "| Eval Case ID | Status | `final_response_match_v2` | `rubric_quality_v1` | `safety_v1` | `policy_grounded_factuality` |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for eval_id, info in summary["per_case"].items():
        ms = info["metrics"]
        lines.append(
            f"| `{eval_id}` | {info['status']} | "
            f"{_fmt_score(ms.get('final_response_match_v2', {}).get('score'))} | "
            f"{_fmt_score(ms.get('rubric_based_final_response_quality_v1', {}).get('score'))} | "
            f"{_fmt_score(ms.get('safety_v1', {}).get('score'))} | "
            f"{_fmt_score(ms.get('policy_grounded_factuality', {}).get('score'))} |"
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_comparison_report(
    baseline: dict[str, Any],
    revised: dict[str, Any],
    out_path: Path,
) -> None:
    lines = [
        "# Challenge 4 — Baseline vs. Revised Prompt Evaluation Comparison",
        "",
        f"**Eval Set:** `{baseline['eval_set_id']}` ({baseline['total_cases']} cases)  ",
        "**Evaluation CLI:** `adk eval challenge_4_evaluation challenge_4_evaluation/evals/cymbal_customer_service.evalset.json --config_file_path=challenge_4_evaluation/evals/test_config.json --print_detailed_results`",
        "",
        "## 1. Executive Summary",
        "",
        f"- **Baseline Cases Passed:** {baseline['cases_passed']} / {baseline['total_cases']}",
        f"- **Revised Cases Passed:** {revised['cases_passed']} / {revised['total_cases']}",
        "",
        "| Metric | Baseline Mean | Revised Mean | Delta |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for m in PRIMARY_METRICS:
        b = baseline["averages"][m]
        r = revised["averages"][m]
        delta = (
            f"{(r - b):+.3f}" if (b is not None and r is not None) else "n/a"
        )
        lines.append(f"| `{m}` | {_fmt_score(b)} | {_fmt_score(r)} | {delta} |")

    lines.extend(["", "## 2. Case-by-Case Comparison", ""])
    lines.append(
        "| Eval Case ID | Baseline Status | Revised Status | Factuality (B -> R) | Rubric Quality (B -> R) | Safety (B -> R) |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for eval_id, b_info in baseline["per_case"].items():
        r_info = revised["per_case"].get(eval_id, {})
        b_m = b_info.get("metrics", {})
        r_m = r_info.get("metrics", {})
        lines.append(
            f"| `{eval_id}` | {b_info.get('status')} | {r_info.get('status')} | "
            f"{_fmt_score(b_m.get('policy_grounded_factuality', {}).get('score'))} -> "
            f"{_fmt_score(r_m.get('policy_grounded_factuality', {}).get('score'))} | "
            f"{_fmt_score(b_m.get('rubric_based_final_response_quality_v1', {}).get('score'))} -> "
            f"{_fmt_score(r_m.get('rubric_based_final_response_quality_v1', {}).get('score'))} | "
            f"{_fmt_score(b_m.get('safety_v1', {}).get('score'))} -> "
            f"{_fmt_score(r_m.get('safety_v1', {}).get('score'))} |"
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run baseline vs. revised ADK evaluations and generate reports."
    )
    parser.add_argument(
        "--from-history",
        action="store_true",
        help="Build reports from the two latest `.evalset_result.json` files without re-running `adk eval`.",
    )
    parser.add_argument(
        "--cooldown",
        type=int,
        default=65,
        help="Seconds to sleep between baseline and revised runs to reset Vertex TPM quota.",
    )
    args = parser.parse_args()

    if args.from_history:
        files = _list_history_files()
        if len(files) < 2:
            raise SystemExit("Need at least 2 saved .evalset_result.json runs.")
        baseline_res = parse_eval_set_result_json(files[-2].read_text(encoding="utf-8"))
        revised_res = parse_eval_set_result_json(files[-1].read_text(encoding="utf-8"))
    else:
        baseline_res = run_adk_eval(
            "baseline", REPORTS_DIR / "raw_results" / "baseline_adk_eval.log"
        )
        if args.cooldown > 0:
            print(f"\n>>> Cooling down {args.cooldown}s to reset Vertex TPM quota...")
            time.sleep(args.cooldown)
        revised_res = run_adk_eval(
            "revised", REPORTS_DIR / "raw_results" / "revised_adk_eval.log"
        )

    baseline_summary = summarize_eval_set_result(baseline_res)
    revised_summary = summarize_eval_set_result(revised_res)

    write_baseline_report(
        baseline_summary, REPORTS_DIR / "baseline_eval_report.md"
    )
    write_comparison_report(
        baseline_summary,
        revised_summary,
        REPORTS_DIR / "evaluation_comparison_report.md",
    )
    print("\nReports written:")
    print(f"  - {REPORTS_DIR / 'baseline_eval_report.md'}")
    print(f"  - {REPORTS_DIR / 'evaluation_comparison_report.md'}")


if __name__ == "__main__":
    main()
