# AI Skills Validation Workshop — Google ADK

Five standalone learning and demo apps built with the **Google Agent Development Kit (`google-adk`)** and **Gemini 2.5 Flash** on Google Cloud.

## Challenges

| # | App | What it demonstrates | Launch UI (solo) |
| :--- | :--- | :--- | :--- |
| 1 | [`challenge_1_workflows`](./challenge_1_workflows/README.md) | **Coolness Verification Bureau** — root router/handoffs, 3-stage `SequentialAgent` (Research → Validate → Refine), shared session state, and human-in-the-loop feedback | `./run_web.sh 1` |
| 2 | [`challenge_2_rag`](./challenge_2_rag/README.md) | **NovaCorp Knowledge Hub** — multi-agent routing (`AgentTool`) between Vertex AI RAG Engine (`VertexAiRagRetrieval`), live Google Search, and policy synthesis | `./run_web.sh 2` |
| 3 | [`challenge_3_mcp`](./challenge_3_mcp/README.md) | **MCP Tooling** — custom Python MCP server (stdio) + Google Developer Knowledge MCP server (Streamable HTTP) behind a root router | `./run_web.sh 3` |
| 4 | [`challenge_4_evaluation`](./challenge_4_evaluation/README.md) | **Cymbal Retail Support & Eval** — Gemini-generated ADK `EvalSet`, built-in LLM/rubric judges, custom metrics, and baseline vs. revised prompt comparison | `./run_web.sh 4` |
| 5 | [`challenge_5_deployment`](./challenge_5_deployment/README.md) | **Coach Nova (Workout Coach)** — self-contained `adk create` app ready to run locally or deploy to Cloud Run | `./run_web.sh 5` |

## Quickstart

### 1. Environment

```bash
export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_CLOUD_PROJECT="$(gcloud config get-value project)"
export GOOGLE_CLOUD_LOCATION="us-central1"
```

Ensure `aiplatform.googleapis.com` is enabled on your project and Application Default Credentials are active (`gcloud auth application-default login` if not in Cloud Shell).

### 2. Run one challenge in the ADK Web UI

Each challenge runs **by itself** on port 8000 (pass `--port N` to change ports):

```bash
./run_web.sh 1          # or: ./run_web.sh challenge_1_workflows
./run_web.sh 5          # or: ./challenge_5_deployment/run_app.sh
./run_web.sh --all      # optional: load all five together
```

In Google Cloud Shell, click **Web Preview → Preview on port 8000** (`run_web.sh` includes `--allow_origins "*"` for the Cloud Shell proxy).

You can also call ADK directly on any single folder:

```bash
adk web --port 8000 --allow_origins "*" challenge_5_deployment
adk run challenge_5_deployment
```

### 3. CLI demos & offline tests

```bash
# CLI showcase or interactive chat (calls Gemini)
python3 challenge_1_workflows/main.py
python3 challenge_1_workflows/main.py --interactive

# Offline tests (no LLM calls)
python3 challenge_1_workflows/test_challenge1.py
python3 challenge_2_rag/test_challenge2.py
python3 challenge_3_mcp/test_challenge3.py          # requires: pip install "google-adk[mcp]"
python3 challenge_4_evaluation/test_challenge4.py   # requires: rouge-score
python3 challenge_5_deployment/test_challenge5.py
```

## ADK Design Conventions

- **Pure `google-adk`**: built only with ADK primitives (`Agent`, `SequentialAgent`, `AgentTool`, `McpToolset`, `ToolContext`, `Runner`, `InMemorySessionService`, `EvalSet`).
- **Standard ADK discovery**: every app folder is a valid Python identifier exporting `root_agent` (and `agent`) in `agent.py`, re-exported via `__init__.py` (`from . import agent`).
- **Isolated apps**: each folder runs standalone via `adk web <app_dir>`, `adk run <app_dir>`, or `adk deploy`.
- **Resilience**: all LLM agents configure `RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)` from `google.adk.workflow`.
