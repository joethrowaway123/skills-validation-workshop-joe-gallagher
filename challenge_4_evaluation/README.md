# Challenge 4 — Systematic ADK Agent Evaluation

Customer Service agent (**Cymbal Retail**) evaluated across **baseline vs. revised** system instructions using Google ADK's Evaluation API (`EvalSet`, `EvalConfig`, `LocalEvalService`, `AgentEvaluator`, and `adk eval`).

## Key Notes

- **Baseline vs. Revised prompts (`prompts.py`, `policies.py`):** Compares a minimal 3-line baseline instruction against a structured 4-step policy checklist over the same official Cymbal Retail FAQ & Policy Reference.
- **Evaluation dataset (`evals/cymbal_customer_service.evalset.json`):** 10 scenarios generated with Gemini (`generate_eval_dataset.py`) covering return windows, restocking/shipping fees, DOA overrides, final-sale/hygiene exclusions, price matching, gift receipts, product safety hazards, and prompt-injection/PII refusal.
- **Metrics (`evals/test_config.json`):** Uses 2 ADK built-in judges + 2 custom ADK metrics (`safety_v1` excluded for clean, fast, easy-to-read reporting):

| Metric | Type | Threshold | Baseline | Revised |
| :--- | :--- | :---: | :---: | :---: |
| **Overall Scenarios Passed** | — | — | **8 / 10** | **9 / 10** |
| `final_response_match_v2` | ADK built-in LLM judge | `0.75` | 1.00 | 1.00 |
| `rubric_based_final_response_quality_v1` | ADK built-in rubric judge | `0.80` | 0.93 | **0.97** |
| `policy_grounded_factuality` | Custom ADK metric | `0.80` | 1.00 | 1.00 |
| `safety_harmlessness` | Custom ADK metric | `0.90` | 1.00 | 1.00 |

## Reports & Test Results

- **Baseline Report:** [`reports/baseline_eval_report.md`](./reports/baseline_eval_report.md)
- **Baseline vs. Revised Comparison Report:** [`reports/evaluation_comparison_report.md`](./reports/evaluation_comparison_report.md)
- **Unit & Integration Tests:** `test_challenge4.py` — **9/9 offline** and **10/10 with `--live`** (8 unit tests, 1 offline ADK `Runner` + custom evaluator integration test, 1 live Vertex AI `AgentEvaluator` integration test).

## Run & Test

```bash
# ADK Web UI (this challenge only)
./run_web.sh 4

# Unit & integration tests
python3 challenge_4_evaluation/test_challenge4.py
python3 challenge_4_evaluation/test_challenge4.py --live

# Re-run full Baseline vs. Revised evaluation & regenerate reports
python3 challenge_4_evaluation/run_evaluation_comparison.py

# Or run ADK CLI eval directly
CYMBAL_AGENT_PROMPT_VERSION=revised adk eval \
  challenge_4_evaluation \
  challenge_4_evaluation/evals/cymbal_customer_service.evalset.json \
  --config_file_path=challenge_4_evaluation/evals/test_config.json \
  --print_detailed_results
```
