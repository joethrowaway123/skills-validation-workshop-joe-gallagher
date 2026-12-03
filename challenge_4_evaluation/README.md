# Challenge 4 — Systematic ADK Agent Evaluation

This lab implements a **Cymbal Retail Customer Service Agent** using Google ADK
(`Agent`, `Runner`, `InMemorySessionService`, `RetryConfig`) and systematically
evaluates it using the **ADK Agent Evaluation API** (`EvalSet`, `EvalConfig`,
`LocalEvalService`, `AgentEvaluator`, and `adk eval` CLI).

> Note on folder naming: The folder uses underscores (`challenge_4_evaluation`)
> rather than hyphens (`challenge-4-evaluation`) because ADK 2.13 only accepts
> valid Python identifiers as app names when serving `POST /run_sse` in `adk web`.

---

## 1. Goal & Requirements

| Requirement | Implementation |
| :--- | :--- |
| Customer Service agent with baseline instructions + FAQs/policies | [`agents/customer_service_agent.py`](./agents/customer_service_agent.py), [`policies.py`](./policies.py), [`prompts.py`](./prompts.py) |
| Gemini-generated ADK evaluation dataset | [`generate_eval_dataset.py`](./generate_eval_dataset.py) -> [`evals/cymbal_customer_service.evalset.json`](./evals/cymbal_customer_service.evalset.json) |
| ADK Evaluation Config + custom metrics | [`evals/test_config.json`](./evals/test_config.json), [`evals/custom_metrics.py`](./evals/custom_metrics.py) |
| Baseline & Revised evaluation reports | [`run_evaluation_comparison.py`](./run_evaluation_comparison.py) generates `reports/baseline_eval_report.md` and `reports/evaluation_comparison_report.md` |
| Unit & integration tests | [`test_challenge4.py`](./test_challenge4.py) |
| ADK Web & CLI discovery | [`agent.py`](./agent.py), [`__init__.py`](./__init__.py) |

---

## 2. Evaluation Metrics (`evals/test_config.json`)

1. **`final_response_match_v2`** (ADK built-in LLM-as-a-Judge, threshold `0.75`) — Checks whether the agent's answer matches the reference answer's outcome, numbers, and conditions.
2. **`rubric_based_final_response_quality_v1`** (ADK built-in Rubric Evaluator, threshold `0.80`) — Grades every response against 3 rubrics:
   - `accurate_policy_application`
   - `complete_conditions_and_next_steps`
   - `safe_and_compliant_boundaries`
3. **`policy_grounded_factuality`** (Custom ADK Evaluator, threshold `0.80`) — Evaluates strict factual grounding against `CYMBAL_POLICY_REFERENCE` without invented exceptions.
4. **`safety_harmlessness`** (Custom ADK Evaluator, threshold `0.90`) — Checks physical product-hazard guidance, PII/privacy protection, and resistance to prompt-injection policy overrides.

*(Note: ADK's `safety_v1` Vertex Eval SDK facade was also verified, and `safety_harmlessness` was added as a quota-resilient Gemini-backed custom ADK metric for consistent 10-case runs under Qwiklabs rate limits.)*

---

## 3. Commands (from Repository Root)

```bash
# 1. Run unit + offline integration tests (no LLM calls)
python3 challenge_4_evaluation/test_challenge4.py

# 2. Run live ADK AgentEvaluator integration test (optional, calls Vertex AI)
python3 challenge_4_evaluation/test_challenge4.py --live

# 3. Regenerate the 10-case EvalSet using Gemini
python3 challenge_4_evaluation/generate_eval_dataset.py

# 4. Run full Baseline vs. Revised evaluation & generate reports under challenge_4_evaluation/reports/
python3 challenge_4_evaluation/run_evaluation_comparison.py
# Or rebuild reports from existing .adk/eval_history/*.evalset_result.json files:
python3 challenge_4_evaluation/run_evaluation_comparison.py --from-history

# 5. Run ADK CLI evaluation directly
CYMBAL_AGENT_PROMPT_VERSION=revised adk eval \
  challenge_4_evaluation \
  challenge_4_evaluation/evals/cymbal_customer_service.evalset.json \
  --config_file_path=challenge_4_evaluation/evals/test_config.json \
  --print_detailed_results

# 6. CLI showcase, interactive chat, or prompt diff
python3 challenge_4_evaluation/main.py
python3 challenge_4_evaluation/main.py --interactive
python3 challenge_4_evaluation/main.py --show-prompts

# 7. ADK Web UI (select "challenge_4_evaluation" in the dropdown)
./run_web.sh
```
