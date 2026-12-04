# Skills Validation Workshop — Joe Gallagher

This repository contains the complete implementation of the 5-part **AI Skills Validation Workshop** for Joe Gallagher.

> [!IMPORTANT]
> **MANDATORY CORE CONSTRAINT — MUST USE ADK:**
> Every lab in this repository **MUST** be implemented using the **Google Agent Development Kit (`google-adk`)**.
> Do **NOT** use LangChain, CrewAI, AutoGen, or custom raw LLM wrappers. All agents, routing mechanisms, workflows, session services, and tool contexts must strictly adhere to the official `google-adk` framework patterns and best practices.

---

## 1. Project Overview & Workshop Goals

The goal of this workshop is to design, implement, test, and demonstrate 5 distinct production-grade agentic architectures using Google Cloud ADK powered by Gemini on Vertex AI.

| Lab / Challenge | Title & Primary Goal | Status |
| :--- | :--- | :--- |
| **Challenge 1** (`challenge_1_workflows`) | **The Coolness Verification Bureau** — a funny multi-agent system that decides if a user's "new cool kid" slang word is cool.<br/>Root agent routing/handoffs, 3-stage sequential workflow (Research $\rightarrow$ Validate $\rightarrow$ Refine), data passing via session state, and human-in-the-loop vibe check. | **Completed & Verified** |
| **Challenge 2** (`challenge_2_rag`) | **Enterprise RAG Agent with Document Storage & Grounded Retrieval**<br/>Grounded knowledge base search, multi-document policy synthesis, Cloud Storage bucket integration, and strict citations. | **Completed & Verified** |
| **Challenge 3** (`challenge_3_mcp`) | **Custom MCP server + Google-provided MCP server** — Python functions exposed as MCP tools, a Google documentation MCP sub-agent, and a root router. | **Completed & Verified** |
| **Challenge 4** (`challenge_4_evaluation`) | **Systematic ADK Agent Evaluation** — Cymbal Retail Customer Service Agent evaluated with `EvalSet`, `EvalConfig`, built-in LLM/rubric judges, custom ADK metrics, and baseline vs. revised prompt comparison. | **Completed & Verified** |
| **Challenge 5** (`challenge_5_deployment`) | **Deployable Workout Coach Agent** — a standalone ADK app scaffolded with `adk create`; a simple coach that builds personalized, safe workout plans, packaged for Cloud Run deployment. | **Completed & Verified** |

---

## 2. Environment Setup & Vertex AI Configuration

All labs run against Gemini (`gemini-2.5-flash`) on Google Cloud Vertex AI within the lab project.

Run these environment exports in your terminal before running labs:

```bash
export GOOGLE_GENAI_USE_VERTEXAI=True
export GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-01-ee1df2eabe3f
export GOOGLE_CLOUD_LOCATION=us-central1
```

*(These variables are also automatically exported by the root [`run_web.sh`](./run_web.sh) script).*

---

## 3. Directory Structure

```text
skills-validation-workshop-joe-gallagher/
├── AGENTS.md                 # Repository & ADK development guidance
├── README.md                 # This root orientation and guidelines guide
├── run_web.sh                # 1-click launcher for ADK Web GUI server (Cloud Shell ready)
├── challenge_1_workflows/    # Challenge 1: The Coolness Verification Bureau (slang verdicts)
│   ├── README.md             # Detailed Challenge 1 architectural & usage guide
│   ├── agent.py              # ADK discovery entrypoint (exposes root_agent)
│   ├── __init__.py           # Package exports
│   ├── workflow.py           # 3-Stage SequentialAgent pipeline
│   ├── main.py               # 4-turn automated showcase & interactive CLI runner
│   ├── test_challenge1.py    # Standalone automated test suite (100% passing)
│   ├── agents/               # Specialized ADK LlmAgents
│   │   ├── root_agent.py     # Chief Vibe Officer: routing & handoffs
│   │   ├── greeting_agent.py # Front Desk Hype Coordinator
│   │   ├── researcher.py     # Slang Field Researcher -> research_notes
│   │   ├── validator.py      # Cringe Auditor -> validation_report
│   │   ├── refiner.py        # Verdict Scribe -> refined_output
│   │   └── feedback_agent.py # Vibe Check Referee (human input) -> human_feedback
│   └── tools/
│       ├── slang_tools.py    # ADK ToolContext tools (look_up_slang, record_feedback)
│       └── research_tools.py # Backwards-compatible re-exports
├── challenge_2_rag/          # Challenge 2: Enterprise RAG Agent with Document Storage & Grounding
│   ├── README.md             # Detailed Challenge 2 architectural & usage guide
│   ├── agent.py              # ADK discovery entrypoint (exposes root_agent)
│   ├── __init__.py           # Package exports
│   ├── main.py               # Automated showcase & interactive CLI runner
│   ├── test_challenge2.py    # Standalone automated test suite (100% passing)
│   ├── agents/               # Specialized ADK RAG & Search Agents
│   │   ├── rag_agent.py      # Root router coordinating sub-agents via AgentTool
│   │   ├── doc_search_agent.py # Private search sub-agent (VertexAiRagRetrieval)
│   │   ├── basic_search_agent.py # Live Google Search sub-agent (google_search)
│   │   └── doc_summarizer_agent.py # Policy synthesis & executive summarizer
│   ├── tools/                # ADK Tools & GCS utilities
│   │   ├── rag_engine_store.py # Vertex AI RAG Engine corpus management & retrieval
│   │   ├── rag_tools.py      # Document reader, catalog, GCS fetch, RAG exports
│   │   └── gcs_utils.py      # Document parser, deduplication, and GCS bucket sync
│   └── docs/                 # Synthetic Enterprise Documentation Library
│       ├── company_policies.md
│       ├── it_security_protocols.md
│       ├── cloud_architecture_guidelines.md
│       ├── customer_support_faq.md
│       └── product_catalog.md
├── challenge_3_mcp/          # Challenge 3: Custom Python MCP server + Google Developer Knowledge MCP server
│   ├── README.md             # Detailed Challenge 3 architectural & usage guide
│   ├── agent.py              # ADK discovery entrypoint (root_agent / agent)
│   ├── __init__.py           # Package exports
│   ├── main.py               # 4-turn automated showcase & interactive CLI runner
│   ├── test_challenge3.py    # Standalone automated test suite (no LLM calls)
│   ├── agents/               # Router + two MCP-backed sub-agents
│   │   ├── root_agent.py     # mcp_router: routes by capability
│   │   ├── custom_mcp_agent.py # Sub-agent using our custom Python MCP server
│   │   └── google_knowledge_agent.py # Sub-agent using Google's existing MCP server
│   └── mcp_server/           # Custom MCP server
│       └── server.py         # 8 Python functions exposed as MCP tools over stdio
├── challenge_4_evaluation/   # Challenge 4: Systematic ADK Agent Evaluation (Cymbal Retail)
    ├── README.md             # Detailed Challenge 4 evaluation & usage guide
    ├── agent.py              # ADK discovery entrypoint (root_agent / agent)
    ├── __init__.py           # Package exports
    ├── policies.py           # Cymbal Retail policy & FAQ reference
    ├── prompts.py            # Baseline vs. revised system instructions
    ├── generate_eval_dataset.py # Gemini-generated 10-case ADK EvalSet builder
    ├── run_evaluation_comparison.py # Baseline vs. revised evaluation & report generator
    ├── main.py               # Baseline vs. revised showcase & interactive CLI
    ├── test_challenge4.py    # Unit + offline integration tests (optional --live)
    ├── agents/
    │   └── customer_service_agent.py # Cymbal Retail customer service agent
    └── evals/
        ├── cymbal_customer_service.evalset.json # 10-case ADK EvalSet
        ├── test_config.json  # ADK EvalConfig criteria & custom metrics
        └── custom_metrics.py # policy_grounded_factuality & safety_harmlessness
└── challenge_5_deployment/   # Challenge 5: Standalone deployable workout coach
    ├── README.md             # Detailed Challenge 5 deployment & usage guide
    ├── agent.py              # Workout coach agent + root_agent / agent exports
    ├── __init__.py           # Package exports
    ├── main.py               # Automated showcase & interactive CLI
    ├── test_challenge5.py    # Offline unit + Runner integration tests
    ├── run_app.sh            # Start locally in the standard ADK Web UI (no Docker)
    ├── deploy.sh             # Optional Cloud Run deployment helper (adk deploy cloud_run)
    ├── requirements.txt      # Deployment dependencies
    ├── .env                  # Vertex AI project/location (generated by adk create)
    └── .gitignore            # Ignores .env and .adk/
```

---

## 4. How to Run the ADK Web GUI Server

The Google Agent Development Kit includes a built-in FastAPI + Angular browser interface (`adk web`).

### A. Quick Start (Recommended)
Use the included helper script from the repository root:
```bash
cd ~/skills-validation-workshop-joe-gallagher
./run_web.sh
```

### B. Direct CLI Command
Alternatively, invoke the ADK CLI directly:
```bash
cd ~/skills-validation-workshop-joe-gallagher
adk web --port 8000 --allow_origins "*" .
```

> [!NOTE]
> **Why `--allow_origins "*"` is required in Cloud Shell:**
> Google Cloud Shell accesses local servers through an external reverse proxy domain (`https://<port>-cs-*.cloudshell.dev`). ADK has built-in DNS-rebinding security middleware (`_OriginCheckMiddleware`) that rejects non-localhost `Host` headers by default. Passing `--allow_origins "*"` allows the Cloud Shell Web Preview proxy.

### C. Accessing the Web Interface
1. In Google Cloud Shell, click the **Web Preview** button in the top-right toolbar $\rightarrow$ **Preview on port 8000** (or change port to 8000).
2. The UI will open in your browser.
3. Use the agent dropdown in the top bar to select `challenge_1_workflows` (or any subsequent challenge).
4. Inspect real-time **Chat**, **Multi-Agent Handoff Graph**, **Session State Inspector**, and **Event Traces**.

---

## 5. Challenge 1 Details & How to Run

### Theme: The Coolness Verification Bureau
The user proposes a "new cool kid" word (e.g. `"Is 'skibidi' cool?"`) and a funny but
rigorous bureaucracy of ADK agents decides whether it is cool. Designed for a fast,
memorable demo of every requirement.

### Goal & Requirements
- Build a multi-agent system composed of specialized sub-agents coordinated by a root agent.
- Route incoming requests to the appropriate sub-agent and implement handoffs.
- Execute a deterministic 3-stage research workflow: **Research** $\rightarrow$ **Validate** $\rightarrow$ **Refine**.
- Pass intermediate data across agents using shared **Session State**.
- **Bonus:** Solicit **Human-in-the-Loop** input ("was that verdict adequate?") via the Vibe Check Referee.

### Execution Options for Challenge 1

#### 1. Automated CLI Showcase
Runs an end-to-end demonstration showing query routing, 3-stage pipeline execution, live session state inspection, and feedback logging:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/main.py
```

#### 2. Interactive Terminal Chat
Chat directly with the multi-agent system in an interactive loop:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/main.py --interactive
```

#### 3. Run Automated Tests
Execute the comprehensive test suite verifying agent initialization, tools, sequential workflow execution, and state persistence:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/test_challenge1.py
```

For full architectural diagrams and internal flow details, see [`challenge_1_workflows/README.md`](./challenge_1_workflows/README.md).

---

## 6. Challenge 2 Details & How to Run

### Goal & Requirements
- Build a multi-agent system with two grounding tools: a **Vertex AI RAG Engine** pipeline (`VertexAiRagRetrieval`) and **Google Search** (`google_search`).
- Provision a real Google Cloud RAG datastore (`novacorp-enterprise-knowledge` corpus in Vertex AI RAG Engine, populated from GCS `gs://<project>-rag-docs/docs/`).
- Configure dedicated sub-agents for private enterprise search (`doc_search_agent`) and live public search (`basic_search_agent`).
- Use a root router agent (`rag_coordinator`) to route private, public, and hybrid questions via `AgentTool`.
- Enable automatic discovery in **ADK Web GUI / Agent Playground** under `challenge_2_rag`.

### Execution Options for Challenge 2

#### 1. Automated CLI Showcase
Runs an end-to-end demonstration showing document indexing, multi-turn grounded RAG queries, and live session state inspection:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py
```

#### 2. Interactive Terminal Chat
Chat directly with the RAG agent in an interactive loop:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py --interactive
```

#### 3. Run Automated Tests
Execute the comprehensive test suite verifying document parsing, tool relevance, state tracking, and discovery exports:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/test_challenge2.py
```

#### 4. GCS Bucket Sync (Optional)
Upload synthetic documentation files directly to your Cloud Storage bucket:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py --sync-gcs <YOUR_BUCKET_NAME>
```

For full architectural diagrams and internal flow details, see [`challenge_2_rag/README.md`](./challenge_2_rag/README.md).

---

## 7. Challenge 3 Details & How to Run

### Goal & Requirements
- Build a custom MCP server that exposes Python functions as callable tools.
- Configure a sub-agent to use the custom MCP server via `McpToolset` (stdio).
- Configure a second sub-agent to use an existing MCP server provided by Google
  (Google's Developer Knowledge MCP server over Streamable HTTP).
- Create a root agent that routes questions to the appropriate MCP sub-agent.

### Execution Options for Challenge 3

#### 1. Automated CLI Showcase
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_3_mcp/main.py
```

#### 2. Interactive Terminal Chat
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_3_mcp/main.py --interactive
```

#### 3. Tool Discovery / Automated Tests (no LLM calls)
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_3_mcp/main.py --list-tools
python3 challenge_3_mcp/main.py --list-google-tools
python3 challenge_3_mcp/test_challenge3.py
```

The MCP Python SDK is required: `python3 -m pip install "google-adk[mcp]"`.
In the ADK Web dropdown select **`challenge_3_mcp`**. The folder uses underscores
because ADK only accepts Python identifiers as app names.
For full architecture and usage details, see [`challenge_3_mcp/README.md`](./challenge_3_mcp/README.md).

---

## 8. Challenge 4 Details & How to Run

### Goal & Requirements
- Implement a **Cymbal Retail Customer Service Agent** with `google-adk` grounded in official company policies and FAQs (`policies.py`, `prompts.py`).
- Generate a 10-case ADK `EvalSet` (`evals/cymbal_customer_service.evalset.json`) using Gemini (`generate_eval_dataset.py`).
- Evaluate the agent using ADK's `EvalConfig`, built-in LLM/rubric evaluators (`final_response_match_v2`, `rubric_based_final_response_quality_v1`), and custom ADK metrics (`policy_grounded_factuality`, `safety_harmlessness`).
- Compare **baseline** vs. **revised** system instructions with `run_evaluation_comparison.py` and `adk eval`.

### Execution Options for Challenge 4

```bash
cd ~/skills-validation-workshop-joe-gallagher

# Offline unit & mocked-runner integration tests (no LLM calls)
python3 challenge_4_evaluation/test_challenge4.py

# Baseline vs. revised CLI demo or interactive chat
python3 challenge_4_evaluation/main.py
python3 challenge_4_evaluation/main.py --interactive

# Full baseline vs. revised ADK evaluation & report generation
python3 challenge_4_evaluation/run_evaluation_comparison.py

# Direct ADK CLI evaluation
CYMBAL_AGENT_PROMPT_VERSION=revised adk eval \
  challenge_4_evaluation \
  challenge_4_evaluation/evals/cymbal_customer_service.evalset.json \
  --config_file_path=challenge_4_evaluation/evals/test_config.json \
  --print_detailed_results
```

In the ADK Web dropdown select **`challenge_4_evaluation`**.
For full metric and usage details, see [`challenge_4_evaluation/README.md`](./challenge_4_evaluation/README.md).

---

## 9. Challenge 5 Details & How to Run

### Theme: Deployable Workout Coach Agent

A standalone ADK app scaffolded with `adk create challenge_5_deployment` and customized
into a simple workout coach. It asks about goals, experience, schedule, equipment, and
injuries, then produces a safe weekly plan with warm-ups, sets × reps, rest, and
progression rules. It has **no dependency on challenges 1–4** and is packaged for
Cloud Run deployment.

### Execution Options for Challenge 5

```bash
cd ~/skills-validation-workshop-joe-gallagher

# Start the app locally in the standard ADK Web UI (no Docker/deployment)
./challenge_5_deployment/run_app.sh

# Same UI for all apps: ./run_web.sh then select "challenge_5_deployment"

# Offline unit + Runner integration tests (no LLM calls)
python3 challenge_5_deployment/test_challenge5.py

# Inspect the system instruction (no LLM call), automated showcase, or interactive chat
python3 challenge_5_deployment/main.py --show-instruction
python3 challenge_5_deployment/main.py
python3 challenge_5_deployment/main.py --interactive

# OPTIONAL real cloud deployment (Cloud Build/Docker - not needed to run locally)
./challenge_5_deployment/deploy.sh --dry-run
./challenge_5_deployment/deploy.sh --confirm
```

For full local-run and deployment details, see [`challenge_5_deployment/README.md`](./challenge_5_deployment/README.md).

---

## 10. Context Recovery Instructions for AI Agents

> [!TIP]
> **Instructions for Future Agent Invocations / Context Clears:**
> When a user session resumes or context is refreshed, read this file and `AGENTS.md` first. Remember:
> 1. **Framework:** Everything must be built with `google.adk` (`Agent`/`LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `ToolContext`, `Runner`, `InMemorySessionService`, `McpToolset`, `EvalSet`, etc.).
> 2. **Model:** Use `gemini-2.5-flash` with Vertex AI configuration (`GOOGLE_GENAI_USE_VERTEXAI=True`, project `qwiklabs-gcp-01-ee1df2eabe3f`, location `us-central1`). (`challenge_4_evaluation` uses `gemini-2.5-flash-lite` for evaluation judges.)
> 3. **Rate Limits:** Include `RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)` from `google.adk.workflow` on all LLM agents to handle sequential multi-agent rate spikes gracefully.
> 4. **Discovery:** Always maintain an `agent.py` in each challenge folder assigning `root_agent` and `agent = root_agent`. Folder names must be valid Python identifiers (underscores, no hyphens).
> 5. **Web GUI:** Run with `./run_web.sh` or `adk web --port 8000 --allow_origins "*" .`
> 6. **Implemented Challenges:** `challenge_1_workflows` (Coolness Verification Bureau), `challenge_2_rag` (Vertex AI RAG Engine + Google Search), `challenge_3_mcp` (Custom stdio MCP + Google Developer Knowledge HTTP MCP), `challenge_4_evaluation` (Cymbal Retail evaluation & prompt comparison), and `challenge_5_deployment` (standalone workout coach, Cloud Run deployment helper).
