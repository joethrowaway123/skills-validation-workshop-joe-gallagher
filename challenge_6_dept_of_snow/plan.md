# Alaska Department of Snow (ADS) — Implementation Plan

This plan tracks the step-by-step build of the **Alaska Department of Snow (ADS) Storm Response Multi-Agent System** inside `challenge_6_dept_of_snow/` using **Google ADK** and **Gemini 3 Flash (`gemini-3-flash-preview` on Vertex AI `global`)**.

> **Status:** All local components, MCP servers, RAG grounding, Google Search, evaluation suite, and deployment scripts are built and verified. Ready for local testing before deploying to Vertex AI Agent Engine and registering in Gemini Enterprise.

## Architecture Overview

- **Root Routing Agent (`ads_storm_coordinator`)**: Routes operator requests to specialized sub-agents, calls live Google Search when needed, and answers policy/governance questions.
  - **`field_dispatch_agent`** — Plow fleet telemetry, priority-tier dispatch, shift-safety checks, and depot-to-corridor routing.
  - **`road_status_agent`** — Live corridor conditions, road closure thresholds, status updates, driving ETAs, and detour analysis.
  - **`public_comms_agent`** — Official 511 public safety alerts, motorist advisories, template compliance, and privacy/PII enforcement.
  - **`realtime_search_agent`** (wrapped as `AgentTool`) — Dedicated ADK `google_search` sub-agent for real-time Alaska weather and NWS advisories.
- **MCP Servers (`mcp_servers/`)**:
  - `ads_backend_server.py` — Simulated live ADS backend (plow fleet, dispatch tickets, road sensors/closures, 511 public alerts) over stdio MCP.
  - `maps_server.py` — Routing, winter-adjusted ETAs, geocoding, and detour lookup over stdio MCP using **OSRM** (`router.project-osrm.org`) + curated Alaska locations (with optional Google Maps API support and offline fallback).
- **RAG Pipeline (`docs/` + `rag/`)**:
  - Four synthetic ADS policy & procedure documents (`ADS-POL-001` through `ADS-POL-004`).
  - Vertex AI RAG Engine integration (`agentplatform.Client.rag`) with seamless local grounded chunk retrieval fallback, plus optional GCS/corpus provisioning script (`setup_rag_corpus.py`).
- **Agent Evaluation (`evals/` + `run_eval.py`)**:
  - Storm-response `EvalSet` (8 scenarios), fast ADK `final_response_match_v2` judge + custom `ads_policy_grounding` metric (`gemini-3-flash-preview`), and Markdown report generation.
- **Deployment & Gemini Enterprise Registration**:
  - Local testing launcher (`run_app.sh`), `.agent_engine_config.json`, `deploy_agent_engine.sh`, and `register_gemini_enterprise.sh` (all guarded with `--dry-run` / `--confirm` until user testing is complete).

---

## Step-by-Step Checklist

- [x] **Step 1 — ADS Policy Documents & RAG Pipeline (`docs/`, `rag/`)**
  - [x] Author 4 realistic ADS policy documents (`ADS-POL-001` Plow Dispatch, `ADS-POL-002` Road Closures, `ADS-POL-003` Public Communications, `ADS-POL-004` Data Privacy & AI Governance).
  - [x] Implement `rag/rag_store.py` (document loader, Vertex AI RAG Engine client + local fallback, ADK tool functions `query_ads_policies`, `read_ads_policy`, `list_ads_policies`).
  - [x] Add `setup_rag_corpus.py` for optional GCS upload + Vertex AI RAG corpus creation.

- [x] **Step 2 — MCP Servers (`data/`, `mcp_servers/`)**
  - [x] Create realistic Alaska storm seed data (`data/ads_backend_seed.json`) covering major highways, plow units (including shift-limit edge case), sensors, and alerts.
  - [x] Implement `mcp_servers/ads_backend_server.py` (stdio MCP server with 6 backend tools and isolated mutable runtime state).
  - [x] Implement `mcp_servers/maps_server.py` (stdio MCP server using free live OSRM routing + optional Google Maps API + offline haversine fallback, with 3 routing/detour tools).

- [x] **Step 3 — ADK Multi-Agent System (`agents/`, `agent.py`, `__init__.py`, `main.py`)**
  - [x] Implement `agents/model_config.py` (`gemini-3-flash-preview` on Vertex AI `global` + `RetryConfig`).
  - [x] Implement `agents/realtime_search_agent.py` (ADK `google_search` specialist).
  - [x] Implement `agents/mcp_toolsets.py` (shared `McpToolset` factories passing clean env & absolute paths).
  - [x] Implement `agents/field_dispatch_agent.py`, `agents/road_status_agent.py`, and `agents/public_comms_agent.py`.
  - [x] Wire `agent.py` (`ads_storm_coordinator` root router exporting `root_agent` and `agent`), `__init__.py`, and `main.py` CLI (`--interactive`, `--prompt`, `--list-tools`, `--demo`, `--show-instruction`).

- [x] **Step 4 — Storm-Response Evaluation Suite (`evals/`, `run_eval.py`)**
  - [x] Create `evals/storm_response.evalset.json` (8 storm-response ADK `EvalCase` scenarios).
  - [x] Create `evals/custom_metrics.py` (`ads_policy_grounding`) and `evals/test_config.json` (fast 2-metric config without slow `safety_v1`).
  - [x] Create `run_eval.py` (ADK `LocalEvalService` runner + Markdown report generator).

- [x] **Step 5 — Deployment & Gemini Enterprise Registration Assets (Pre-Deployment Ready)**
  - [x] Update `requirements.txt` for standalone & Agent Engine deployment.
  - [x] Create `run_app.sh` (local ADK Web UI launcher).
  - [x] Create `.agent_engine_config.json`, `deploy_agent_engine.sh`, and `register_gemini_enterprise.sh` (with `--dry-run` and `--confirm` safety guards).
  - [x] Update `README.md` with architecture diagram, local testing steps, eval instructions, and post-testing Gemini Enterprise deployment steps.

- [x] **Step 6 — Local Verification (Completed Before Cloud Deployment)**
  - [x] Offline + live unit/MCP/OSRM/Gemini tests pass (`python3 challenge_6_dept_of_snow/test_challenge6.py --live` — 12/12 OK).
  - [x] Storm-response ADK evaluation executed (`python3 challenge_6_dept_of_snow/run_eval.py` — 8/8 `ads_policy_grounding=1.00`, 7/8 overall PASS, report written to `reports/storm_eval_report.md`).
  - [x] **Deployed & Registered in Gemini Enterprise:**
    - Vertex AI RAG Engine Corpus (`ads-snow-policies`, `us-west1`): `projects/939972378226/locations/us-west1/ragCorpora/4611686018427387904`
    - Vertex AI Agent Engine (`us-central1`): `projects/939972378226/locations/us-central1/reasoningEngines/5589195011351642112`
    - Gemini Enterprise App (`global`): `ads-storm-response-app` (`Alaska Department of Snow`)
    - Registered Agent (`ENABLED`, `ALL_USERS`): `projects/939972378226/locations/global/collections/default_collection/engines/ads-storm-response-app/assistants/default_assistant/agents/4607921771891879614`
