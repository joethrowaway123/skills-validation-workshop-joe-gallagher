# Workshop — Instructor Evaluation Guide

Six standalone agent applications built with the **Google Agent Development Kit (`google-adk`)** on Google Cloud (Vertex AI, Vertex AI RAG Engine, Agent Engine, and Gemini Enterprise).

> **Note on RAG Challenges (Challenges 2 & 6):** Both RAG apps query real **Google Cloud Vertex AI RAG Engine** corpora backed by Google Cloud Storage. The local `docs/*.md` files in those folders are source seed documents used during corpus ingestion/setup (and serve only as an offline fallback when running unit tests without GCP access).

---

## Quick Overview & Evidence Links

| # | Challenge | Focus | Evidence (Screenshots & Reports) | Launch Local UI |
| :-: | :--- | :--- | :--- | :--- |
| 1 | [`challenge_1_workflows`](./challenge_1_workflows/README.md) | Multi-agent router, 3-stage `SequentialAgent`, shared state, HITL feedback | [`updated1.png`](./challenge_1_workflows/screenshots/updated1.png), [`updated2.png`](./challenge_1_workflows/screenshots/updated2.png) | `./run_web.sh 1` |
| 2 | [`challenge_2_rag`](./challenge_2_rag/README.md) | Private **Vertex AI RAG Engine** + live Google Search via `AgentTool` | [`sample.png`](./challenge_2_rag/screenshots/sample.png) | `./run_web.sh 2` |
| 3 | [`challenge_3_mcp`](./challenge_3_mcp/README.md) | Custom Python stdio MCP + Google Developer Knowledge Streamable HTTP MCP | [`Untitled.png`](./challenge_3_mcp/screenshots/Untitled.png), [`Untitled 2.png`](./challenge_3_mcp/screenshots/Untitled%202.png) | `./run_web.sh 3` |
| 4 | [`challenge_4_evaluation`](./challenge_4_evaluation/README.md) | Customer service agent, Gemini-generated `EvalSet`, baseline vs. revised reports | [`baseline_eval_report.md`](./challenge_4_evaluation/reports/baseline_eval_report.md), [`evaluation_comparison_report.md`](./challenge_4_evaluation/reports/evaluation_comparison_report.md) | `./run_web.sh 4` |
| 5 | [`challenge_5_deployment`](./challenge_5_deployment/README.md) | Standalone workout coach deployed to Agent Engine & Gemini Enterprise | [`quick agent test.png`](./challenge_5_deployment/screenshots/quick%20agent%20test.png), [`in playground.png`](./challenge_5_deployment/screenshots/in%20playground.png), [`deployed on platform.png`](./challenge_5_deployment/screenshots/deployed%20on%20platform.png), [`deployed on enterprise.png`](./challenge_5_deployment/screenshots/deployed%20on%20enterprise.png), [`enterprise works.png`](./challenge_5_deployment/screenshots/enterprise%20works.png) | `./run_web.sh 5` |
| 6 | [`challenge_6_dept_of_snow`](./challenge_6_dept_of_snow/README.md) | Capstone: Alaska Dept. of Snow (Multi-agent + MCP + **Vertex AI RAG** + Search + Eval + Gemini Enterprise) | [`storm_eval_report.md`](./challenge_6_dept_of_snow/reports/storm_eval_report.md), [`screenshots/`](./challenge_6_dept_of_snow/screenshots) (7 screenshots: pre-deploy, Agent Engine, Gemini Enterprise live chats) | `./run_web.sh 6` |

---

## Environment Setup (To Run Live)

```bash
export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_CLOUD_PROJECT="$(gcloud config get-value project)"
export GOOGLE_CLOUD_LOCATION="us-central1"
```

Prerequisites: `aiplatform.googleapis.com` enabled, active Application Default Credentials (`gcloud auth application-default login` if outside Cloud Shell), and `developerknowledge.googleapis.com` enabled for Challenge 3. In Cloud Shell, use **Web Preview → Preview on port 8000** after running `./run_web.sh <1-6>`.

---

## How to Evaluate Each Challenge

### Challenge 1 — Multi-Agent Workflows & HITL (`challenge_1_workflows`)
- **Review screenshots:** [`updated1.png`](./challenge_1_workflows/screenshots/updated1.png) (router → greeting → `research_pipeline` tool + state) and [`updated2.png`](./challenge_1_workflows/screenshots/updated2.png) (3-stage `SequentialAgent` graph + HITL `feedback_agent`).
- **Run tests:** `python3 challenge_1_workflows/test_challenge1.py`
- **Run live UI / CLI:** `./run_web.sh 1` or `python3 challenge_1_workflows/main.py`
- **Try prompts:** `"What is this place and what can you do?"` → `"Vibe check: is 'skibidi' cool?"` → `"Yes, that verdict is adequate."`

### Challenge 2 — Enterprise RAG + Google Search (`challenge_2_rag`)
- **RAG verification:** Queries live **Vertex AI RAG Engine** (`novacorp-enterprise-knowledge` via `VertexAiRagRetrieval` and `agentplatform.Client.rag`, populated from GCS). `challenge_2_rag/docs/*.md` are seed docs for corpus setup (offline fallback only when GCP is unreachable).
- **Review screenshot:** [`sample.png`](./challenge_2_rag/screenshots/sample.png) (hybrid query combining internal policy `POL-2026-V3` with live Google Search standing desk prices).
- **Run tests:** `python3 challenge_2_rag/test_challenge2.py`
- **Run live UI / CLI:** `./run_web.sh 2` or `python3 challenge_2_rag/main.py`
- **Try prompts:** `"Check NovaCorp's home office allowance in POL-2026-V3, then search Google for current standing desk prices."`

### Challenge 3 — Model Context Protocol (`challenge_3_mcp`)
- **Review screenshots:** [`Untitled.png`](./challenge_3_mcp/screenshots/Untitled.png) (custom Python stdio MCP calculator tools) and [`Untitled 2.png`](./challenge_3_mcp/screenshots/Untitled%202.png) (Google Developer Knowledge hosted Streamable HTTP MCP returning GCS Python docs).
- **Run tests & tool discovery:**
  ```bash
  python3 challenge_3_mcp/test_challenge3.py
  python3 challenge_3_mcp/main.py --list-tools
  python3 challenge_3_mcp/main.py --list-google-tools
  ```
- **Run live UI / CLI:** `./run_web.sh 3` or `python3 challenge_3_mcp/main.py`

### Challenge 4 — Systematic Agent Evaluation (`challenge_4_evaluation`)
- **Review evaluation reports:**
  - Baseline report (8/10 passed): [`challenge_4_evaluation/reports/baseline_eval_report.md`](./challenge_4_evaluation/reports/baseline_eval_report.md)
  - Baseline vs. Revised comparison (8/10 → 9/10 passed, rubrics 0.93 → 0.97): [`challenge_4_evaluation/reports/evaluation_comparison_report.md`](./challenge_4_evaluation/reports/evaluation_comparison_report.md)
- **Run unit & integration tests:**
  ```bash
  python3 challenge_4_evaluation/test_challenge4.py         # 9/9 offline unit + Runner integration tests
  python3 challenge_4_evaluation/test_challenge4.py --live  # 10/10 including live ADK AgentEvaluator test
  ```
- **Re-run full comparison or launch UI:** `python3 challenge_4_evaluation/run_evaluation_comparison.py` or `./run_web.sh 4`

### Challenge 5 — Deployment to Agent Engine & Gemini Enterprise (`challenge_5_deployment`)
- **Review screenshots:**
  - Local & Playground testing: [`quick agent test.png`](./challenge_5_deployment/screenshots/quick%20agent%20test.png), [`in playground.png`](./challenge_5_deployment/screenshots/in%20playground.png)
  - Deployed on Vertex AI Agent Runtime (`us-central1`): [`deployed on platform.png`](./challenge_5_deployment/screenshots/deployed%20on%20platform.png)
  - Registered & working in Gemini Enterprise: [`deployed on enterprise.png`](./challenge_5_deployment/screenshots/deployed%20on%20enterprise.png), [`enterprise works.png`](./challenge_5_deployment/screenshots/enterprise%20works.png)
- **Run tests:** `python3 challenge_5_deployment/test_challenge5.py`
- **Run live UI:** `./run_web.sh 5` or `./challenge_5_deployment/run_app.sh`

### Challenge 6 — Capstone: Alaska Department of Snow (`challenge_6_dept_of_snow`)
- **RAG & Cloud verification:** Policies (`ADS-POL-001`..`004`) are hosted in **Google Cloud Vertex AI RAG Engine** (`ads-snow-policies`, `us-west1`, ingested from GCS via `setup_rag_corpus.py`; local `docs/*.md` are setup seed files + offline test fallback). Combines 3 specialist sub-agents, 2 stdio MCP servers (ADS backend + live OSRM routing), live Google Search, ADK evaluation, Vertex AI Agent Engine deployment, and Gemini Enterprise registration.
- **Review evaluation report:** [`challenge_6_dept_of_snow/reports/storm_eval_report.md`](./challenge_6_dept_of_snow/reports/storm_eval_report.md) (Baseline 6/8 → Revised 7/8, `ads_policy_grounding` 0.94 → 1.00).
- **Review screenshots:**
  - Pre-deployment ADK Web UI testing (OSRM routing + RAG shift-cap enforcement): [`predeploy-testing.png`](./challenge_6_dept_of_snow/screenshots/predeploy-testing.png), [`predeploy-test2.png`](./challenge_6_dept_of_snow/screenshots/predeploy-test2.png)
  - Gemini Enterprise deployment & Agent Gallery: [`deployed.png`](./challenge_6_dept_of_snow/screenshots/deployed.png), [`deployed2.png`](./challenge_6_dept_of_snow/screenshots/deployed2.png)
  - Live Gemini Enterprise conversations (fleet/RAG, OSRM driving ETA, real-time weather search): [`1.png`](./challenge_6_dept_of_snow/screenshots/1.png), [`2.png`](./challenge_6_dept_of_snow/screenshots/2.png), [`3.png`](./challenge_6_dept_of_snow/screenshots/3.png)
- **Run tests & evals:**
  ```bash
  python3 challenge_6_dept_of_snow/test_challenge6.py
  python3 challenge_6_dept_of_snow/run_eval.py --compare
  ```
- **Run live UI:** `./run_web.sh 6` or `./challenge_6_dept_of_snow/run_app.sh`
