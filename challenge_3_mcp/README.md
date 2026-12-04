# Challenge 3 — Model Context Protocol (Custom MCP + Google MCP)

ADK router agent combining a **custom Python MCP server** (over stdio) and **Google's hosted Developer Knowledge MCP server** (over Streamable HTTP).

## Key Notes

- **Custom MCP server (`mcp_server/server.py`):** Exposes 8 Python tools (`add`, `subtract`, `multiply`, `divide`, `power`, `celsius_to_fahrenheit`, `kilometers_to_miles`, `count_words`) connected via ADK `McpToolset` + `StdioConnectionParams`.
- **Google Developer Knowledge MCP (`agents/google_knowledge_agent.py`):** Connects directly to `https://developerknowledge.googleapis.com/mcp` via `McpToolset` + `StreamableHTTPConnectionParams` using Application Default Credentials (`Authorization` + `X-Goog-User-Project`) for `answer_query`, `search_documents`, and `get_documents`.

## Architecture

```mermaid
flowchart TD
    User([User]) --> Router[mcp_router]
    Router -->|Math / conversions| Custom[custom_mcp_agent<br/>McpToolset stdio]
    Router -->|Google Cloud / ADK docs| Google[google_knowledge_agent<br/>McpToolset Streamable HTTP]

    Custom --> PyServer[mcp_server/server.py<br/>8 Python tools]
    Google --> DevKnow[developerknowledge.googleapis.com/mcp<br/>answer_query / search_documents / get_documents]
```

## Screenshots

- [`screenshots/Untitled.png`](./screenshots/Untitled.png) — ADK Web UI showing `mcp_router` → `custom_mcp_agent` executing `multiply` and `add` over the custom Python stdio MCP server.
- [`screenshots/Untitled 2.png`](./screenshots/Untitled%202.png) — ADK Web UI showing handoff to `google_knowledge_agent` calling `search_documents` on Google's Developer Knowledge MCP server for official GCS Python code.

## Run & Test

```bash
# Prerequisites (if not already enabled/installed)
python3 -m pip install "google-adk[mcp]"
gcloud services enable developerknowledge.googleapis.com

# ADK Web UI (this challenge only)
./run_web.sh 3

# CLI demo / interactive chat
python3 challenge_3_mcp/main.py
python3 challenge_3_mcp/main.py --interactive

# Tool discovery & tests (no LLM calls)
python3 challenge_3_mcp/main.py --list-tools
python3 challenge_3_mcp/main.py --list-google-tools
python3 challenge_3_mcp/test_challenge3.py
```
