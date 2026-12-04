# Challenge 3 — Model Context Protocol (Custom MCP + Google MCP)

Combines a **custom Python MCP server** (over stdio) and **Google's hosted Developer Knowledge MCP server** (over Streamable HTTP) under one ADK router agent.

## Architecture

```mermaid
flowchart TD
    User([User]) --> Router[mcp_router]
    Router -->|Math / conversions| Custom[custom_mcp_agent<br/>McpToolset stdio]
    Router -->|Google Cloud / ADK docs| Google[google_knowledge_agent<br/>McpToolset Streamable HTTP]

    Custom --> PyServer[mcp_server/server.py<br/>8 Python tools]
    Google --> DevKnow[developerknowledge.googleapis.com/mcp<br/>answer_query / search_documents / get_documents]
```

## Key Files

- `agent.py` / `__init__.py` — ADK discovery entry point (`root_agent`)
- `agents/root_agent.py` — `mcp_router` delegating by capability
- `agents/custom_mcp_agent.py` — `McpToolset` + `StdioConnectionParams`
- `agents/google_knowledge_agent.py` — `McpToolset` + `StreamableHTTPConnectionParams` with ADC quota-project auth headers
- `mcp_server/server.py` — 8 Python tools (`add`, `subtract`, `multiply`, `divide`, `power`, `celsius_to_fahrenheit`, `kilometers_to_miles`, `count_words`)
- `main.py` — CLI demo, interactive chat, and `--list-tools` / `--list-google-tools`
- `test_challenge3.py` — offline tests including a real stdio MCP round trip

## Prerequisites

```bash
python3 -m pip install "google-adk[mcp]"
gcloud services enable developerknowledge.googleapis.com
```

## Run Standalone

```bash
# ADK Web UI (this challenge only)
./run_web.sh 3

# CLI showcase / interactive chat
python3 challenge_3_mcp/main.py
python3 challenge_3_mcp/main.py --interactive

# Tool discovery & tests (no LLM calls)
python3 challenge_3_mcp/main.py --list-tools
python3 challenge_3_mcp/main.py --list-google-tools
python3 challenge_3_mcp/test_challenge3.py
```

### Sample Demo Prompts
- *"Use the custom calculator MCP server: what is (128 * 24) + 57?"*
- *"Using Google's documentation MCP server, how do I list GCS buckets in Python?"*
- *"First compute 128 * 24 + 57 with your calculator MCP tools, then look up Python GCS bucket listing with Google's MCP server."*
