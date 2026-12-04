# Challenge 6 — Alaska Department of Snow (ADS) Storm Response System

Capstone multi-agent winter storm operations assistant built with **Google ADK (`google-adk`)** and **Gemini 3 Flash (`gemini-3-flash-preview`)**, combining **Vertex AI RAG Engine**, **custom MCP servers**, **live Google Search**, **ADK agent evaluation**, **Vertex AI Agent Engine deployment**, and **Gemini Enterprise** registration.

## Key Notes (RAG Grounding & Cloud Deployment)

- **Live Google Cloud Vertex AI RAG Engine:** All four ADS policy documents (`ADS-POL-001` through `ADS-POL-004`) are hosted in a real **Vertex AI RAG Engine** corpus (`ads-snow-policies`, `us-west1`, backed by Google Cloud Storage) queried via `agentplatform.Client.rag` (`rag/rag_store.py`).
- **Role of local `docs/ads_*.md` files:** The markdown files under `docs/` are **source seed documents** uploaded to GCS and ingested into Vertex AI RAG Engine via `setup_rag_corpus.py`. They are only used locally as an offline fallback when GCP/Vertex AI RAG Engine is unavailable (e.g., offline unit tests with `ADS_RAG_OFFLINE=1`).
- **Live MCP & Search Integrations:**
  - **ADS Backend MCP (`mcp_servers/ads_backend_server.py`):** 6 stdio MCP tools for fleet telemetry, plow dispatch (with 12h/11h shift-cap guards), road sensors/closures, and 511 alerts.
  - **Maps / OSRM Routing MCP (`mcp_servers/maps_server.py`):** 3 stdio MCP tools calling live **OSRM** (`router.project-osrm.org`) for Alaska driving distances, winter-adjusted ETAs, and detour routes.
  - **Real-time Search (`agents/realtime_search_agent.py`):** Dedicated ADK `google_search` specialist wrapped as `AgentTool` for live NWS advisories and Anchorage weather.
- **Deployed to Google Cloud & Gemini Enterprise:** Deployed to **Vertex AI Agent Engine** (`us-central1`, `deploy_agent_engine.sh`) and registered in **Gemini Enterprise** (`ads-storm-response-app`, `register_gemini_enterprise.sh`).

## Architecture

```mermaid
flowchart TD
    GE["Gemini Enterprise Workspace<br/>(ads-storm-response-app)"] --> Root["ads_storm_coordinator<br/>(ADK Root Router)"]

    Root -->|Plows & Safety| Dispatch["field_dispatch_agent"]
    Root -->|Closures & ETAs| Road["road_status_agent"]
    Root -->|511 Alerts & Privacy| Comms["public_comms_agent"]
    Root -->|Live Weather| Search["realtime_search_agent<br/>(ADK google_search)"]
    Root -->|Policies & AI Ban| RAG[("Google Cloud Vertex AI RAG Engine<br/>ads-snow-policies / ADS-POL-001..004")]

    Dispatch --> BackendMCP["ADS Backend MCP Server<br/>(stdio: fleet, dispatch, sensors, 511)"]
    Dispatch --> MapsMCP["Maps & OSRM Routing MCP<br/>(stdio: live OSRM routes & detours)"]
    Dispatch --> RAG

    Road --> BackendMCP
    Road --> MapsMCP
    Road --> RAG
    Road --> Search

    Comms --> BackendMCP
    Comms --> MapsMCP
    Comms --> RAG
    Comms --> Search
```

## Evaluation Report & Screenshots

- **Evaluation & Hill-Climbing Report:** [`reports/storm_eval_report.md`](./reports/storm_eval_report.md) — Baseline **6/8** → Revised **7/8** scenarios passed (`ads_policy_grounding`: `0.94` → **`1.00`** across all 8 storm scenarios).
- **Pre-Deployment Local ADK Web UI Testing:**
  - [`screenshots/predeploy-testing.png`](./screenshots/predeploy-testing.png) — Multi-agent dispatch (`field_dispatch_agent`) querying `query_ads_policies` (RAG) and live OSRM routing to enforce `ADS-POL-001` 12-hour shift cap.
  - [`screenshots/predeploy-test2.png`](./screenshots/predeploy-test2.png) — Live OSRM MCP `get_driving_route` winter-adjusted ETA (Fairbanks → Homer, 579.4 mi).
- **Deployed on Vertex AI Agent Engine & Gemini Enterprise:**
  - [`screenshots/deployed.png`](./screenshots/deployed.png) — Google Cloud Console Gemini Enterprise Apps (`ads-storm-response-app`).
  - [`screenshots/deployed2.png`](./screenshots/deployed2.png) — `ADS Storm Response Assistant` published in Gemini Enterprise Agent Gallery.
  - [`screenshots/1.png`](./screenshots/1.png) — Live Gemini Enterprise chat checking fleet telemetry (`List Plow Fleet`, `Get Road Status`, `Query Ads Policies`).
  - [`screenshots/2.png`](./screenshots/2.png) — Live Gemini Enterprise chat querying Anchorage → Palmer driving distance & winter-adjusted ETA via live OSRM MCP.
  - [`screenshots/3.png`](./screenshots/3.png) — Live Gemini Enterprise chat checking real-time Anchorage weather via `Realtime Search` (`google_search`).

## Run, Test, Evaluate & Deploy

```bash
# Offline unit & MCP tests (no LLM calls)
python3 challenge_6_dept_of_snow/test_challenge6.py

# Local ADK Web UI
./run_web.sh 6
# or: ./challenge_6_dept_of_snow/run_app.sh

# Storm-response evaluation (Baseline vs. Revised)
python3 challenge_6_dept_of_snow/run_eval.py --compare

# Provision Vertex AI RAG Engine corpus (setup)
python3 challenge_6_dept_of_snow/setup_rag_corpus.py --dry-run
python3 challenge_6_dept_of_snow/setup_rag_corpus.py --confirm

# Deploy to Vertex AI Agent Engine & register in Gemini Enterprise
./challenge_6_dept_of_snow/deploy_agent_engine.sh --dry-run
./challenge_6_dept_of_snow/register_gemini_enterprise.sh --list-engines
```
