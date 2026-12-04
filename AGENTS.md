# Repository guidance

`opencode.json` loads `README.md` and wires the `adk-docs` MCP server. Verify `google-adk` signatures against `adk-docs` or the installed SDK instead of guessing.

## Hard constraints
- Use `google-adk` only (`Agent`, `SequentialAgent`, `AgentTool`, `ToolContext`, `Runner`, `InMemorySessionService`, `McpToolset`, `EvalSet`). No LangChain, CrewAI, AutoGen, or raw LLM wrappers.
- Agent model is `gemini-2.5-flash` on Google Cloud (`challenge_4_evaluation` uses `gemini-2.5-flash-lite` for evaluation judges).
- LLM agents carry `RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)` imported from `google.adk.workflow`.

## Layout & entrypoints
- Standalone apps: `challenge_1_workflows`, `challenge_2_rag`, `challenge_3_mcp`, `challenge_4_evaluation`, `challenge_5_deployment`.
- Every app directory MUST be a valid Python identifier (underscores, no hyphens): ADK 2.13's `/list-apps` discovers hyphenated folders, but `POST /run_sse` returns 404 (`Invalid agent name`).
- Standard ADK entrypoint pattern: each app's `agent.py` creates `root_agent` once (plus `agent = root_agent`) and `__init__.py` re-exports `from . import agent` and `from .agent import root_agent`.
- Use `if __package__:` for dual relative/bare imports in `agent.py` and `main.py` so real `ImportError`s (such as missing optional packages) are not masked.

## Commands (from repo root)
- Web UI (one app at a time):
  - `./run_web.sh <1-5>` (or `./run_web.sh <app_dir>`, `./run_web.sh --all`) — runs `adk web` on port 8000 with `--allow_origins "*"` (required for Cloud Shell proxy).
  - `./challenge_5_deployment/run_app.sh` — completely self-contained local UI launcher for Challenge 5.
  - `./challenge_5_deployment/deploy.sh --dry-run` / `--confirm` — optional Cloud Run deployment via `adk deploy cloud_run`.
- Standalone tests (no pytest, no LLM calls unless `--live` is passed):
  - `python3 challenge_1_workflows/test_challenge1.py`
  - `python3 challenge_2_rag/test_challenge2.py`
  - `python3 challenge_3_mcp/test_challenge3.py` (needs `mcp`)
  - `python3 challenge_4_evaluation/test_challenge4.py` (needs `rouge-score`; optional `--live`)
  - `python3 challenge_5_deployment/test_challenge5.py`
- CLI demos & evaluation runners:
  - `python3 challenge_1_workflows/main.py` (`--interactive`)
  - `python3 challenge_2_rag/main.py` (`--interactive`, `--sync-gcs BUCKET`)
  - `python3 challenge_3_mcp/main.py` (`--interactive`, `--list-tools`, `--list-google-tools`)
  - `python3 challenge_4_evaluation/main.py` (`--interactive`, `--version baseline|revised`, `--show-prompts`)
  - `python3 challenge_4_evaluation/generate_eval_dataset.py`
  - `python3 challenge_4_evaluation/run_evaluation_comparison.py` (`--from-history`)
  - `python3 challenge_5_deployment/main.py` (`--interactive`, `--show-instruction`)

## Environment & ADK 2.13 quirks
- `google-adk` (2.13.0) is installed system-wide; optional extras (`mcp`, `rouge-score`) may need installing in a fresh Cloud Shell VM.
- Prefer `GOOGLE_GENAI_USE_ENTERPRISE=1` (ADK 2.13 deprecates `GOOGLE_GENAI_USE_VERTEXAI`), `GOOGLE_CLOUD_PROJECT` from env or `gcloud config get-value project` (never hardcode ephemeral Qwiklabs project IDs), and `GOOGLE_CLOUD_LOCATION=us-central1`. Auth uses ambient ADC.
- State templating: `{key}` injects `session.state[key]` and raises `KeyError` if absent; use `{key?}` for optional keys (see `challenge_1_workflows/agents/feedback_agent.py`).
- `challenge_2_rag/tools/rag_engine_store.py` connects to Vertex AI RAG Engine (`agentplatform.Client.rag`) when available and falls back to deduplicated local docs offline.
- MCP SDK v2 (`mcp>=2`) renamed `FastMCP` to `MCPServer`; `challenge_3_mcp/mcp_server/server.py` shims both. Stdio MCP subprocesses do not inherit custom env vars unless passed via `StdioServerParameters(env=...)`. `McpToolset.get_tools()` and `await toolset.close()` must run in the same `asyncio` event loop.
- Google's Developer Knowledge MCP (`https://developerknowledge.googleapis.com/mcp`) requires `developerknowledge.googleapis.com` enabled and ADC credentials with a quota project (`X-Goog-User-Project`) passed in `StreamableHTTPConnectionParams(headers=...)`.
