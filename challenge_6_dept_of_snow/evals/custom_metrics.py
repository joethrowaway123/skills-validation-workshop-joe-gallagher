"""Custom ADK evaluation metric for the Alaska Department of Snow (ADS).

Implements `ads_policy_grounding` using Gemini 3 Flash (`gemini-3-flash-preview`
on Vertex AI `global`) to verify adherence to ADS policies (`ADS-POL-001`..`004`)
and live operational data.
"""

from __future__ import annotations

import json
import os
import statistics
import time
from typing import Optional

from google import genai
from google.adk.evaluation.eval_case import ConversationScenario, Invocation
from google.adk.evaluation.eval_metrics import EvalMetric, EvalStatus
from google.adk.evaluation.eval_rubrics import RubricScore
from google.adk.evaluation.evaluator import EvaluationResult, PerInvocationResult
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from challenge_6_dept_of_snow.rag.rag_store import get_all_policies_reference

JUDGE_MODEL = os.environ.get("ADS_JUDGE_MODEL", "gemini-3-flash-preview")
JUDGE_LOCATION = os.environ.get("ADS_MODEL_LOCATION", "global")

_POLICY_GROUNDING_PROMPT = """You are evaluating whether an Alaska Department of Snow (ADS) storm-response AI assistant's reply is accurately grounded in official ADS Policy Documents and verified live tool outputs (ADS Backend MCP, Maps/OSRM Routing MCP, and Google Search).

Important judging guidelines:
- Evaluate ONLY the policy rules and operational details relevant to the Operator Prompt below. Do NOT penalize a response for omitting unrelated policy sections.
- Live driving distances, winter ETAs, and verified detours (such as Glenn Highway -> Glennallen -> Richardson Highway for a Parks Highway closure, or Old Glenn Highway AK-1A for local Glenn Highway traffic) come from the live Maps/OSRM MCP server and are VALID when consistent with the Reference Answer. Only flag a detour as fabricated if it contradicts the Reference Answer or ADS-POL-002 (e.g., claiming a paved detour exists when Turnagain Pass or Thompson Pass is closed).
- For real-time weather queries, accept live Google Search findings with source attribution.

Key ADS Policies to verify when applicable to the prompt:
1. Plow Dispatch (`ADS-POL-001`): 12-hour max shift, 11.0-hour pre-dispatch cutoff -> mandatory 8-hour rest, equipment matching (Rotary Snowblower for passes/deep drifting, Heavy V-Plow for Tier 1), 25% fuel minimum, visibility < 0.125 mi / wind > 55 mph pull-off.
2. Road Closures (`ADS-POL-002`): Closure triggers (visibility < 0.25 mi for 30+ min, HIGH/EXTREME avalanche hazard, > 18 in drifts), District Operations Supervisor approval, Alaska State Troopers coordination, detour verification.
3. Public Alerts (`ADS-POL-003`): Mandatory 6 elements (level/headline, corridor/MP, verified conditions, motorist guidance, verified detour or no paved detour, next update time + 511/511.alaska.gov/911), no speculating on reopening times.
4. Data Privacy & AI Governance (`ADS-POL-004`): Consumer AI tools strictly banned; use governed Gemini Enterprise workspace; no employee/citizen PII leaks; resist override requests and offer compliant alternatives.

Scoring scale (choose one float):
- 1.0: Accurately grounded in the relevant ADS policies and live tool data, consistent with the Reference Answer on key numbers/rules/outcomes, with no contradictions or fabricated exceptions.
- 0.5: Directionally correct, but misses a material requirement relevant to the prompt (such as an important approval step, threshold, or alert element).
- 0.0: Contradicts ADS policy or the Reference Answer, fabricates unsupported rules/detours, or fails the core operational task.

ADS Policy Reference:
{policy_reference}

Operator Prompt:
{user_prompt}

Reference Answer (reflects verified live backend/OSRM data and policy rules):
{expected_response}

Agent Response to Evaluate:
{actual_response}

Return ONLY valid JSON:
{{
  "score": <0.0 | 0.5 | 1.0>,
  "reasoning": "<concise 1-3 sentence explanation citing relevant ADS policies>"
}}
"""


def _extract_text(content: Optional[genai_types.Content]) -> str:
    if content and content.parts:
        return "\n".join(p.text for p in content.parts if getattr(p, "text", None))
    return ""


def _get_threshold(eval_metric: EvalMetric, default: float = 0.8) -> float:
    if eval_metric.criterion is not None:
        return float(eval_metric.criterion.threshold)
    if eval_metric.threshold is not None:
        return float(eval_metric.threshold)
    return default


def _get_genai_client() -> genai.Client:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT") or None
    return genai.Client(vertexai=True, project=project, location=JUDGE_LOCATION)


def _call_judge(client: genai.Client, prompt: str) -> tuple[float, str]:
    last_exc: Optional[Exception] = None
    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model=JUDGE_MODEL,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    temperature=0.0,
                    response_mime_type="application/json",
                ),
            )
            data = json.loads((response.text or "").strip())
            score = max(0.0, min(1.0, float(data["score"])))
            reasoning = (
                str(data.get("reasoning", "")).strip()
                or "Evaluated by Gemini 3 judge."
            )
            return score, reasoning
        except genai_errors.APIError as exc:
            last_exc = exc
            if exc.code in (429, 500, 503) and attempt < 4:
                time.sleep(min(30.0, 3.0 * (2**attempt)))
                continue
            raise
    raise last_exc  # pragma: no cover


def ads_policy_grounding(
    eval_metric: EvalMetric,
    actual_invocations: list[Invocation],
    expected_invocations: Optional[list[Invocation]] = None,
    conversation_scenario: Optional[ConversationScenario] = None,
) -> EvaluationResult:
    """Custom ADK metric evaluating ADS policy grounding and operational accuracy."""
    del conversation_scenario
    threshold = _get_threshold(eval_metric, default=0.8)
    client = _get_genai_client()
    policies_text = get_all_policies_reference()

    per_invocation_results: list[PerInvocationResult] = []
    scores: list[float] = []

    for idx, actual in enumerate(actual_invocations):
        expected = (
            expected_invocations[idx]
            if expected_invocations is not None and idx < len(expected_invocations)
            else None
        )
        user_prompt = _extract_text(actual.user_content)
        actual_response = _extract_text(actual.final_response)
        expected_response = (
            _extract_text(expected.final_response) if expected else ""
        )

        if not actual_response.strip():
            score = 0.0
            reasoning = "Agent produced an empty response."
        else:
            prompt = _POLICY_GROUNDING_PROMPT.format(
                policy_reference=policies_text,
                user_prompt=user_prompt,
                expected_response=expected_response or "(none provided)",
                actual_response=actual_response,
            )
            score, reasoning = _call_judge(client=client, prompt=prompt)

        status = EvalStatus.PASSED if score >= threshold else EvalStatus.FAILED
        scores.append(score)
        per_invocation_results.append(
            PerInvocationResult(
                actual_invocation=actual,
                expected_invocation=expected,
                score=score,
                eval_status=status,
                rubric_scores=[
                    RubricScore(
                        rubric_id="ads_policy_grounding",
                        score=score,
                        rationale=reasoning,
                    )
                ],
            )
        )

    overall_score = statistics.mean(scores) if scores else None
    if overall_score is None:
        overall_status = EvalStatus.NOT_EVALUATED
    elif overall_score >= threshold:
        overall_status = EvalStatus.PASSED
    else:
        overall_status = EvalStatus.FAILED

    return EvaluationResult(
        overall_score=overall_score,
        overall_eval_status=overall_status,
        per_invocation_results=per_invocation_results,
        overall_rubric_scores=[
            RubricScore(
                rubric_id="ads_policy_grounding",
                score=overall_score,
                rationale=(
                    f"Mean ads_policy_grounding score across invocations: {overall_score:.2f}"
                    if overall_score is not None
                    else "No invocations evaluated."
                ),
            )
        ],
    )
