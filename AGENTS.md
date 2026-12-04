# Repository guidance

`opencode.json` already loads `README.md` as an instruction and wires the `adk-docs` MCP server. Use `adk-docs` to verify `google-adk` signatures before writing agent code instead of guessing.

## Hard constraints
- Use `google-adk` only (`Agent`/`LlmAgent`, `SequentialAgent`, `ToolContext`, `Runner`, `InMemorySessionService`, `McpToolset`). No LangChain, CrewAI, AutoGen, or raw LLM wrappers. Agent model is `gemini-2.5-flash` on Vertex AI (`challenge_4_evaluation` uses `gemini-2.5-flash-lite` for evaluation judges).
- LLM agents carry `RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)` imported from `google.adk.workflow` (unusual module path, required in this installed ADK version).

## Layout & entrypoints
- Implemented apps: `challenge_1_workflows`, `challenge_2_rag`, `challenge_3_mcp`, `challenge_4_evaluation`, `challenge_5_deployment` (standalone workout coach app scaffolded with `adk create`). Start it locally in the standard ADK Web UI with `./challenge_5_deployment/run_app.sh` (port 8000, `PORT` override), same UI as `./run_web.sh`; `deploy.sh` is an **optional** Cloud Run deployment path (Cloud Build/Docker) and requires `--confirm`.
- Every app directory MUST be a valid Python identifier (underscores, no hyphens): ADK 2.13's `/list-apps` discovers hyphenated folders, but `POST /run_sse` returns 404 (`Invalid agent name`).
- Each app's `agent.py` exports `root_agent` and `agent` for `adk web`. `main.py` is a standalone CLI demo, not used by `adk web`.
- Keep the `try: from .agents... / except ImportError: from agents...` dual-import pattern: `main.py` and `test_challenge*.py` prepend the challenge dir to `sys.path` and import bare `agents.*`/`tools.*`, while `adk web` imports the package relatively.

## Commands (from repo root)
- Standalone tests (no pytest, no LLM calls unless `--live` is passed):
  - `python3 challenge_1_workflows/test_challenge1.py`
  - `python3 challenge_2_rag/test_challenge2.py`
  - `python3 challenge_3_mcp/test_challenge3.py`
  - `python3 challenge_4_evaluation/test_challenge4.py` (`--live` runs live Vertex AI `AgentEvaluator` smoke test)
- CLI demos & evaluation runners (call live Gemini on Vertex AI, except `--list-tools`, `--list-google-tools`, `--show-prompts`, and `--from-history`):
  - `python3 challenge_1_workflows/main.py` (`--interactive` for chat)
  - `python3 challenge_2_rag/main.py` (`--interactive`, `--sync-gcs BUCKET`)
  - `python3 challenge_3_mcp/main.py` (`--interactive`, `--list-tools`, `--list-google-tools`)
  - `python3 challenge_4_evaluation/main.py` (`--interactive`, `--version baseline|revised`, `--show-prompts`)
  - `python3 challenge_4_evaluation/generate_eval_dataset.py`
  - `python3 challenge_4_evaluation/run_evaluation_comparison.py` (`--from-history` builds reports from saved `.evalset_result.json` runs)
  - `CYMBAL_AGENT_PROMPT_VERSION=revised adk eval challenge_4_evaluation challenge_4_evaluation/evals/cymbal_customer_service.evalset.json --config_file_path=challenge_4_evaluation/evals/test_config.json --print_detailed_results`
- Web UI: `./run_web.sh` runs `adk web` on port 8000 with `--allow_origins "*"` (required for Cloud Shell proxy; pass `--port N` for another port). Check port 8000 is free first — a second instance fails with `Errno 98`. Verify apps via `curl localhost:8000/list-apps`.

## Environment & framework quirks
- No `pyproject.toml`, `requirements.txt`, lockfile, venv, or CI config. `google-adk` (2.13.0) is installed system-wide; `mcp` (2.3.0) is installed in `~/.local` (for `McpToolset` and Challenge 3's custom MCP server).
- All four `main.py` and `test_challenge*.py` files set `GOOGLE_GENAI_USE_VERTEXAI=True`, `GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-01-ee1df2eabe3f`, `GOOGLE_CLOUD_LOCATION=us-central1` via `os.environ.setdefault`; `run_web.sh` exports them. (`challenge_4_evaluation/run_evaluation_comparison.py` defaults `GOOGLE_CLOUD_LOCATION` to `us-west1` and `challenge_4_evaluation/evals/custom_metrics.py` defaults it to `us-east1` when unset.) Auth uses ambient ADC.
- State templating: `{key}` injects `session.state[key]` (written via `output_key`) and raises `KeyError` if absent. Use `{key?}` for keys that may not exist yet (see `challenge_1_workflows/agents/feedback_agent.py`).
- Startup warning about missing `context_cache_config` is informational, not an error.
- `challenge_2_rag/tools/rag_engine_store.py` connects to Google Cloud Vertex AI RAG Engine (`agentplatform.Client.rag`) using corpus `novacorp-enterprise-knowledge` (`projects/qwiklabs-gcp-01-ee1df2eabe3f/locations/us-central1/ragCorpora/3394750946851422208`) populated from `gs://qwiklabs-gcp-01-ee1df2eabe3f-rag-docs/docs/`, with a deduplicated local fallback when offline.
- MCP SDK v2 (`mcp>=2`) renamed `FastMCP` to `MCPServer` (`mcp.server.mcpserver.MCPServer`); `challenge_3_mcp/mcp_server/server.py` shims both v2 and v1. Pin `mcp<2` only if adding v1-only code.
- Stdio MCP subprocesses (`StdioServerParameters`) do NOT inherit custom env vars via `get_default_environment()` — pass `env=...` explicitly on `StdioServerParameters` when a server needs one (e.g., `GOOGLE_MAPS_API_KEY`).
- In standalone scripts/tests, `McpToolset.get_tools()` and `await toolset.close()` must run in the same `asyncio` event loop to avoid subprocess cleanup warnings.
- Google's Developer Knowledge MCP (`https://developerknowledge.googleapis.com/mcp`) requires `developerknowledge.googleapis.com` enabled on the project and ADC credentials bound to a quota project (`creds.with_quota_project(...)` + `X-Goog-User-Project`). Pass those headers directly in `StreamableHTTPConnectionParams(headers=...)` — `header_provider` is skipped when `readonly_context` is `None`.
