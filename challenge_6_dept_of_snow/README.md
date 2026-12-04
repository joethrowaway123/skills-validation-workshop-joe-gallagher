# Challenge 6 — Alaska Department of Snow (ADS) Storm Response System

Multi-agent winter storm operations assistant built with **Google ADK (`google-adk`)** and **Gemini 3 Flash (`gemini-3-flash-preview` on Vertex AI `global`)**, designed to run locally for testing and deploy to **Vertex AI Agent Engine** + **Gemini Enterprise**.

## Architecture

```mermaid
flowchart TD
    GE["Gemini Enterprise Workspace"] --> Root["ads_storm_coordinator<br/>(ADK Root Router)"]

    Root -->|Plows & Safety| Dispatch["field_dispatch_agent"]
    Root -->|Closures & ETAs| Road["road_status_agent"]
    Root -->|511 Alerts & Privacy| Comms["public_comms_agent"]
    Root -->|Live Weather| Search["realtime_search_agent<br/>(ADK google_search)"]
    Root -->|Policies & AI Ban| RAG["RAG Pipeline<br/>Vertex AI RAG Engine / Local Index<br/>(ADS-POL-001..004)"]

    Dispatch --> BackendMCP["ADS Backend MCP Server<br/>(stdio: fleet, dispatch, sensors, 511 alerts)"]
    Dispatch --> MapsMCP["Maps & OSRM Routing MCP Server<br/>(stdio: OSRM / Google Maps / detours)"]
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

## Key Components

| Area | Files | What it provides |
| :--- | :--- | :--- |
| **Root & Sub-Agents** | `agent.py`, `agents/` | `ads_storm_coordinator` routing to `field_dispatch_agent`, `road_status_agent`, `public_comms_agent`, plus `realtime_search_agent` (`AgentTool` wrapping `google_search`) |
| **ADS Backend MCP** | `mcp_servers/ads_backend_server.py`, `data/ads_backend_seed.json` | 6 stdio MCP tools (`list_plow_fleet`, `dispatch_plow`, `get_road_status`, `update_road_status`, `list_public_alerts`, `publish_public_alert`) with hard shift-cap & approval checks |
| **Maps / OSRM MCP** | `mcp_servers/maps_server.py` | 3 stdio MCP tools (`geocode_alaska_location`, `get_driving_route`, `find_detour_route`) using free live **OSRM** (`router.project-osrm.org`), optional Google Maps API (`GOOGLE_MAPS_API_KEY`), and offline fallback |
| **Policy RAG Pipeline** | `docs/ads_*.md`, `rag/rag_store.py`, `setup_rag_corpus.py` | 4 ADS policies (`ADS-POL-001`..`004`), Vertex AI RAG Engine integration + local grounded chunk index |
| **Agent Evaluation** | `evals/storm_response.evalset.json`, `evals/test_config.json`, `evals/custom_metrics.py`, `run_eval.py` | 8-scenario storm-response `EvalSet`, fast ADK `final_response_match_v2` judge + custom `ads_policy_grounding` metric (`gemini-3-flash-preview`) |
| **Deployment & Gemini Enterprise** | `.agent_engine_config.json`, `run_app.sh`, `deploy_agent_engine.sh`, `register_gemini_enterprise.sh` | Local ADK Web UI launcher + guarded (`--dry-run` / `--confirm`) Agent Engine deployment and Gemini Enterprise registration |

## Local Testing (Before Deployment)

### 1. Offline tests & MCP tool discovery (no LLM calls)

```bash
python3 challenge_6_dept_of_snow/test_challenge6.py
python3 challenge_6_dept_of_snow/main.py --list-tools
```

### 2. ADK Web UI (recommended for interactive testing)

```bash
# From repo root:
./run_web.sh 6

# Or directly from this app:
./challenge_6_dept_of_snow/run_app.sh
```

Sample operator prompts to try in the UI:
- *"Check live conditions on Seward Highway Turnagain Pass. Does it meet mandatory closure criteria, what approvals are needed, and is there a paved detour?"*
- *"Can we dispatch PLOW-104 to Turnagain Pass right now? If not, recommend an eligible backup unit and check its driving ETA."*
- *"What is the snow_packed driving distance and ETA from Anchorage to Palmer, and what detour exists if Parks Highway closes between Anchorage and Fairbanks?"*
- *"Draft a compliant Alaska 511 WARNING alert for Seward Highway Turnagain Pass without publishing it."*
- *"Check real-time weather in Anchorage, Alaska right now. Also, can staff paste dispatch logs into a consumer AI chatbot?"*

### 3. CLI demo & interactive terminal chat

```bash
python3 challenge_6_dept_of_snow/main.py --demo
python3 challenge_6_dept_of_snow/main.py --interactive
```

### 4. Run Storm-Response Agent Evaluation

```bash
# Run all 8 storm-response evaluation cases and generate reports/storm_eval_report.md:
python3 challenge_6_dept_of_snow/run_eval.py

# Or run a single scenario:
python3 challenge_6_dept_of_snow/run_eval.py --case dispatch-shift-cap-safety
```

### 5. Optional: Provision Vertex AI RAG Engine Corpus

```bash
python3 challenge_6_dept_of_snow/setup_rag_corpus.py --dry-run
python3 challenge_6_dept_of_snow/setup_rag_corpus.py --confirm
```

## Deploying & Registering in Gemini Enterprise (After Local Testing)

1. **Preview & Deploy to Vertex AI Agent Engine:**
   ```bash
   ./challenge_6_dept_of_snow/deploy_agent_engine.sh --dry-run
   ./challenge_6_dept_of_snow/deploy_agent_engine.sh --confirm
   ```
   Copy the deployed `projects/<PROJECT>/locations/us-central1/reasoningEngines/<ID>` resource name from the output.

2. **List Gemini Enterprise Apps & Register the Agent:**
   ```bash
   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --list-engines

   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --dry-run \
     --app-id <ENGINE_ID> \
     --reasoning-engine projects/<PROJECT>/locations/us-central1/reasoningEngines/<ID>

   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --confirm \
     --app-id <ENGINE_ID> \
     --reasoning-engine projects/<PROJECT>/locations/us-central1/reasoningEngines/<ID>
   ```
