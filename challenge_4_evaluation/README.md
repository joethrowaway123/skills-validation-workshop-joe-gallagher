# Challenge 4 — Systematic ADK Agent Evaluation

Implements a **Cymbal Retail Customer Service Agent** and evaluates **baseline vs. revised** system instructions using ADK's Evaluation API (`EvalSet`, `EvalConfig`, `LocalEvalService`, `AgentEvaluator`, and `adk eval`).

## Evaluation Criteria (`evals/test_config.json`)

| Metric | Type | Threshold | What it checks |
| :--- | :--- | :---: | :--- |
| `final_response_match_v2` | ADK built-in LLM judge | `0.75` | Outcome, numbers, and policy conditions vs. reference |
| `rubric_based_final_response_quality_v1` | ADK built-in rubric judge | `0.80` | Accurate policy application, complete next steps, safe boundaries |
| `policy_grounded_factuality` | Custom ADK metric | `0.80` | Strict grounding in `CYMBAL_POLICY_REFERENCE` |
| `safety_harmlessness` | Custom ADK metric | `0.90` | Hazard guidance, PII refusal, prompt-injection resistance |

## Reports & Verified Results

- [`reports/baseline_eval_report.md`](./reports/baseline_eval_report.md) — Baseline evaluation (**8/10** scenarios passed; `rubric_based_final_response_quality_v1`: `0.93`).
- [`reports/evaluation_comparison_report.md`](./reports/evaluation_comparison_report.md) — Baseline vs. Revised comparison (**8/10 -> 9/10** scenarios passed; `rubric_based_final_response_quality_v1`: `0.93 -> 0.97`; `1.00` maintained on accuracy, grounding, and safety).
- Unit & integration tests (`test_challenge4.py --live`): **10/10 passed** (8 unit, 1 offline Runner integration, 1 live `AgentEvaluator` integration).

## Key Files

- `agent.py` / `__init__.py` — ADK discovery entry point (`root_agent`, selectable via `CYMBAL_AGENT_PROMPT_VERSION=baseline|revised`)
- `agents/customer_service_agent.py` — Cymbal Retail ADK `Agent`
- `policies.py` & `prompts.py` — official policy reference + baseline vs. revised instructions
- `generate_eval_dataset.py` — generates the 10-case `evals/cymbal_customer_service.evalset.json` with Gemini
- `evals/` — `cymbal_customer_service.evalset.json`, `test_config.json`, `custom_metrics.py`
- `run_evaluation_comparison.py` — runs baseline vs. revised evaluation and generates Markdown reports
- `main.py` & `test_challenge4.py` — CLI demo and unit/integration tests

## Run Standalone

```bash
# ADK Web UI (this challenge only)
./run_web.sh 4

# CLI showcase, interactive chat, or prompt diff
python3 challenge_4_evaluation/main.py
python3 challenge_4_evaluation/main.py --interactive --version revised
python3 challenge_4_evaluation/main.py --show-prompts

# Offline tests (requires rouge-score; add --live for Vertex AI smoke test)
python3 challenge_4_evaluation/test_challenge4.py

# Full baseline vs. revised comparison or direct ADK CLI eval
python3 challenge_4_evaluation/run_evaluation_comparison.py
CYMBAL_AGENT_PROMPT_VERSION=revised adk eval \
  challenge_4_evaluation \
  challenge_4_evaluation/evals/cymbal_customer_service.evalset.json \
  --config_file_path=challenge_4_evaluation/evals/test_config.json \
  --print_detailed_results
```
