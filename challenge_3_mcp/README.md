# Challenge 3 — Model Context Protocol (Custom MCP + Google MCP)

This lab builds a real MCP server from ordinary Python functions and combines it
with an **existing MCP server provided by Google** inside one ADK agentic system.

> Everything uses **Google ADK only** (`Agent`, `McpToolset`, `Runner`,
> `InMemorySessionService`, `RetryConfig`). The custom server uses the official
> MCP Python SDK — no LangChain, CrewAI, AutoGen or custom LLM wrappers.

---

## 1. Goal & Requirements

| Requirement | Where it is satisfied |
| :--- | :--- |
| Custom MCP server exposing Python functions as callable tools | [`mcp_server/server.py`](./mcp_server/server.py) — 8 tools over stdio |
| A sub-agent configured to use the custom MCP server | [`agents/custom_mcp_agent.py`](./agents/custom_mcp_agent.py) — `McpToolset` + `StdioConnectionParams` |
| A sub-agent using an existing MCP server provided by Google | [`agents/google_knowledge_agent.py`](./agents/google_knowledge_agent.py) — Google's official Developer Knowledge MCP server over Streamable HTTP |
| A root agent that routes to the sub-agents | [`agents/root_agent.py`](./agents/root_agent.py) — `mcp_router` with `sub_agents=[...]` |
| ADK Web discovery | [`agent.py`](./agent.py) + [`__init__.py`](./__init__.py): `root_agent` / `agent` |

Both MCP toolsets are created synchronously at agent-construction time, which is
what ADK requires for `adk web` discovery. Connections open lazily on first use.

> The folder uses underscores because ADK 2.13 only accepts Python identifiers
> as app names; a hyphenated folder is discovered but fails at run time.

---

## 2. Architecture

```
                       ┌──────────────────────────┐
     User question ───▶│   mcp_router (root)      │
                       │  routes by capability    │
                       └────────────┬─────────────┘
                                    │ handoff
             ┌──────────────────────┴──────────────────────┐
             ▼                                             ▼
  ┌──────────────────────────┐              ┌──────────────────────────────┐
  │ custom_mcp_agent         │              │ google_knowledge_agent       │
  │ McpToolset (stdio)       │              │ McpToolset (Streamable HTTP) │
  └────────────┬─────────────┘              └───────────────┬──────────────┘
               │ python3 mcp_server/server.py              │ Google-hosted MCP endpoint
               ▼                                             ▼
  ┌──────────────────────────┐              ┌──────────────────────────────┐
  │ 8 Python functions       │              │ Google-provided tools:       │
  │ add/subtract/multiply/   │              │ answer_query,                │
  │ divide/power/conversions │              │ search_documents,            │
  │ count_words              │              │ get_documents                │
  └──────────────────────────┘              └──────────────────────────────┘
```

---

## 3. The custom MCP server

`mcp_server/server.py` is self-contained (MCP SDK + stdlib) and uses the official
`MCPServer` / `FastMCP` decorator API. Tool schemas are generated from the
functions' type hints and docstrings:

| Tool | Purpose |
| :--- | :--- |
| `add(a, b)` | Addition |
| `subtract(a, b)` | Subtraction |
| `multiply(a, b)` | Multiplication |
| `divide(a, b)` | Division (guards division by zero) |
| `power(base, exponent)` | Exponentiation |
| `celsius_to_fahrenheit(celsius)` | Temperature conversion |
| `kilometers_to_miles(kilometers)` | Distance conversion |
| `count_words(text)` | Word counting |

It speaks **stdio**, launched with `sys.executable` and an absolute path to the
script, so it works from any working directory (including `adk web`).

---

## 4. The Google-provided MCP server

We connect to Google's official **Developer Knowledge MCP server**:

```
https://developerknowledge.googleapis.com/mcp
```

It provides grounded access to Google's public developer documentation (ADK,
Vertex AI, Cloud Run, Cloud Storage, Android, Apigee, Gemini APIs, CLI flags and
error messages) through three tools:

- `answer_query` — synthesized, grounded answers to high-level questions.
- `search_documents` — find official documentation pages and snippets.
- `get_documents` — fetch full Markdown content for specific documents.

ADK connects with `StreamableHTTPConnectionParams`. **No extra API key is
required**, but two one-time setup steps are needed in the workshop project:

```bash
gcloud services enable developerknowledge.googleapis.com \
  --project=qwiklabs-gcp-01-ee1df2eabe3f
```

The code mints an ADC bearer token and attaches `with_quota_project(...)` using
`GOOGLE_CLOUD_QUOTA_PROJECT` (falling back to `GOOGLE_CLOUD_PROJECT`), because
Google-hosted APIs reject user ADC without a quota project. Override the
endpoint with `GOOGLE_MCP_URL` if needed.

> If you prefer the Google Maps MCP server instead, the same `McpToolset` pattern
> works with `StdioConnectionParams(StdioServerParameters(command="npx",
> args=["-y", "@modelcontextprotocol/server-google-maps"], env=maps_mcp_env))`.
> That server requires `GOOGLE_MAPS_API_KEY` in `env`, which is why the demo uses
> Developer Knowledge — it runs out of the box.

---

## 5. Environment setup

Install the MCP extra (required by `McpToolset` and the custom server):

```bash
python3 -m pip install "google-adk[mcp]"
```

Vertex AI variables (also exported by the root `run_web.sh`):

```bash
export GOOGLE_GENAI_USE_VERTEXAI=True
export GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-01-ee1df2eabe3f
export GOOGLE_CLOUD_LOCATION=us-central1
```

---

## 6. How to run

From the repository root:

```bash
# Full automated demo: tool discovery + 4 routed turns + state inspection
python3 challenge_3_mcp/main.py

# Interactive chat with both MCP sub-agents
python3 challenge_3_mcp/main.py --interactive

# Discover the custom MCP tools over stdio (no LLM call)
python3 challenge_3_mcp/main.py --list-tools

# Discover Google's MCP tools over HTTP (no LLM call)
python3 challenge_3_mcp/main.py --list-google-tools

# Standalone tests — no LLM calls
python3 challenge_3_mcp/test_challenge3.py

# ADK Web UI, then pick "challenge_3_mcp" in the app dropdown
./run_web.sh
```

Suggested web-UI prompts:

- *"Use the custom calculator MCP server: what is (128 * 24) + 57?"*
- *"Convert 37°C to Fahrenheit with your MCP tools."*
- *"Using Google's documentation MCP server, how do I list GCS buckets in Python?"*
- **Demo both MCPs in one question:** *"Use BOTH of your MCP servers in this order:
  (1) use the custom calculator MCP tools to compute 128 * 24 + 57, and (2) use
  Google's Developer Knowledge MCP server to find the official Python code for
  listing Cloud Storage buckets. Report both results with the tool outputs."*
  The router hands off to `custom_mcp_agent` first (3 calculator tool calls),
  then that agent hands off to `google_knowledge_agent` (documentation tool
  call), so you see both MCP servers execute in one conversation.

---

## 7. What the tests verify

`test_challenge3.py` runs without calling Gemini:

1. Direct Python function outputs (including divide-by-zero handling).
2. All 8 functions registered as MCP tools on the server object.
3. A **real MCP stdio round trip**: ADK `McpToolset` launches
   `mcp_server/server.py`, discovers its tools, and closes cleanly.
4. The Google sub-agent is wired to Google's Developer Knowledge MCP endpoint.
5. The root agent `mcp_router` has exactly the two MCP specialists as sub-agents.
6. `adk web` discovery exports `root_agent` / `agent` from the package.

---

## 8. Troubleshooting

- **`ModuleNotFoundError: mcp`** — install the MCP extra: `python3 -m pip install "google-adk[mcp]"`.
- **Google MCP endpoint returns "Permission denied on the service"** — enable the API: `gcloud services enable developerknowledge.googleapis.com --project=<PROJECT>`.
- **"requires a quota project"** — set `GOOGLE_CLOUD_QUOTA_PROJECT` (or rely on `GOOGLE_CLOUD_PROJECT`); the agent adds `with_quota_project()` automatically.
- **Google MCP endpoint unreachable** — check network / ADC credentials; override with `GOOGLE_MCP_URL`.
- **Port 8000 in use** — a second `adk web` fails with `Errno 98`; stop the first one or pass `--port N` through `run_web.sh`.
- **No tool-call events in CLI** — use the ADK Web UI event trace for full detail; the CLI prints them on each event.
