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
| **Challenge 1** (`challenge-1-workflows`) | **Multi-Agent System with Workflow, Session State, and HITL**<br/>Root agent routing, 3-stage sequential workflow (Research $\rightarrow$ Validate $\rightarrow$ Refine), data passing via session state, and human feedback. | **Completed & Verified** |
| **Challenge 2** (`challenge-2-rag`) | **Enterprise RAG Agent with Document Storage & Grounded Retrieval**<br/>Grounded knowledge base search, multi-document policy synthesis, Cloud Storage bucket integration, and strict citations. | **Completed & Verified** |
| **Lab 3** | *Upcoming Lab 3* | Scaffolded |
| **Lab 4** | *Upcoming Lab 4* | Scaffolded |
| **Lab 5** | *Upcoming Lab 5* | Scaffolded |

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
├── README.md                 # This root orientation and guidelines guide
├── run_web.sh                # 1-click launcher for ADK Web GUI server (Cloud Shell ready)
├── challenge-1-workflows/    # Challenge 1: Multi-Agent System with Workflow, Session State & HITL
│   ├── README.md             # Detailed Challenge 1 architectural & usage guide
│   ├── agent.py              # ADK discovery entrypoint (exposes root_agent)
│   ├── __init__.py           # Package exports
│   ├── workflow.py           # 3-Stage SequentialAgent pipeline
│   ├── main.py               # Automated showcase & interactive CLI runner
│   ├── test_challenge1.py    # Standalone automated test suite (100% passing)
│   ├── agents/               # Specialized ADK LlmAgents
│   │   ├── root_agent.py     # Root coordinator with routing & sub_agents
│   │   ├── greeting_agent.py # Greets & explains system capabilities
│   │   ├── researcher.py     # Queries knowledge base & writes research_notes
│   │   ├── validator.py      # Fact-checks notes & writes validation_report
│   │   ├── refiner.py        # Executive synthesis & writes refined_output
│   │   └── feedback_agent.py # Solicits human adequacy rating & logs review
│   └── tools/
│       └── research_tools.py # Tools using ADK ToolContext (search_knowledge_base, record_feedback)
├── challenge-2-rag/          # Challenge 2: Enterprise RAG Agent with Document Storage & Grounding
│   ├── README.md             # Detailed Challenge 2 architectural & usage guide
│   ├── agent.py              # ADK discovery entrypoint (exposes root_agent)
│   ├── __init__.py           # Package exports
│   ├── main.py               # Automated showcase & interactive CLI runner
│   ├── test_challenge2.py    # Standalone automated test suite (100% passing)
│   ├── agents/               # Specialized ADK RAG Agents
│   │   ├── rag_agent.py      # Root RAG coordinator with strict citation rules
│   │   ├── doc_search_agent.py # Document search & retrieval specialist
│   │   └── doc_summarizer_agent.py # Policy synthesis & executive summarizer
│   ├── tools/                # ADK Tools & GCS utilities
│   │   ├── rag_tools.py      # search_knowledge_base, read_document, list_documents_catalog
│   │   └── gcs_utils.py      # Document parser, local store, and GCS bucket sync
│   └── docs/                 # Synthetic Enterprise Documentation Library
│       ├── company_policies.md
│       ├── it_security_protocols.md
│       ├── cloud_architecture_guidelines.md
│       ├── customer_support_faq.md
│       └── product_catalog.md
├── lab3/                     # Lab 3: Upcoming
├── lab4/                     # Lab 4: Upcoming
└── lab5/                     # Lab 5: Upcoming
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

### Goal & Requirements
- Build a multi-agent system composed of specialized sub-agents coordinated by a root agent.
- Route incoming requests to the appropriate sub-agent and implement handoffs.
- Execute a deterministic 3-stage research workflow: **Research** $\rightarrow$ **Validate** $\rightarrow$ **Refine**.
- Pass intermediate data across agents using shared **Session State**.
- **Bonus:** Solicit **Human-in-the-Loop** input to validate response adequacy.

### Execution Options for Challenge 1

#### 1. Automated CLI Showcase
Runs an end-to-end demonstration showing query routing, 3-stage pipeline execution, live session state inspection, and feedback logging:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-1-workflows/main.py
```

#### 2. Interactive Terminal Chat
Chat directly with the multi-agent system in an interactive loop:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-1-workflows/main.py --interactive
```

#### 3. Run Automated Tests
Execute the comprehensive test suite verifying agent initialization, tools, sequential workflow execution, and state persistence:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-1-workflows/test_challenge1.py
```

For full architectural diagrams and internal flow details, see [`challenge-1-workflows/README.md`](./challenge-1-workflows/README.md).

---

## 6. Challenge 2 Details & How to Run

### Goal & Requirements
- Build an enterprise-grade **Retrieval-Augmented Generation (RAG)** multi-agent system for corporate knowledge bases.
- Implement synthetic case study documentation library (NovaCorp Technologies: Company Policies, IT Security, Cloud Architecture, Customer Support FAQs, Product Catalog).
- Implement ADK tools for document search, section reading, catalog listing, and Cloud Storage bucket integration.
- Ensure strict grounding and explicit citation of document IDs, titles, and sections.
- Enable automatic discovery in **ADK Web GUI / Agent Playground** under `challenge_2_rag`.

### Execution Options for Challenge 2

#### 1. Automated CLI Showcase
Runs an end-to-end demonstration showing document indexing, multi-turn grounded RAG queries, and live session state inspection:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py
```

#### 2. Interactive Terminal Chat
Chat directly with the RAG agent in an interactive loop:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py --interactive
```

#### 3. Run Automated Tests
Execute the comprehensive test suite verifying document parsing, tool relevance, state tracking, and discovery exports:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/test_challenge2.py
```

#### 4. GCS Bucket Sync (Optional)
Upload synthetic documentation files directly to your Cloud Storage bucket:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py --sync-gcs <YOUR_BUCKET_NAME>
```

For full architectural diagrams and internal flow details, see [`challenge-2-rag/README.md`](./challenge-2-rag/README.md).

---

## 7. Labs 3 through 5 (Upcoming)

As new workshop labs are built, each will reside in its own folder (`lab3/`, `lab4/`, `lab5/`) and follow the exact same ADK conventions:
- **`agent.py`**: Exports `root_agent` and `agent` for automatic discovery by `adk web`.
- **`main.py`**: Provides automated CLI showcase and `--interactive` mode.
- **`test_labX.py`**: Comprehensive automated test script.
- **`README.md`**: Complete architectural and operational documentation.

---

## 8. Context Recovery Instructions for AI Agents

> [!TIP]
> **Instructions for Future Agent Invocations / Context Clears:**
> When a user session resumes or context is refreshed, read this file first. Remember:
> 1. **Framework:** Everything must be built with `google.adk` (`LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `ToolContext`, `Runner`, `InMemorySessionService`, etc.).
> 2. **Model:** Use `gemini-2.5-flash` with Vertex AI configuration (`GOOGLE_GENAI_USE_VERTEXAI=True`, project `qwiklabs-gcp-01-ee1df2eabe3f`, location `us-central1`).
> 3. **Rate Limits:** Include `RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)` from `google.adk.workflow` on all LLM sub-agents to handle sequential multi-agent rate spikes gracefully.
> 4. **Discovery:** Always maintain an `agent.py` in each lab folder assigning `root_agent = create_root_agent()` and `agent = root_agent`.
> 5. **Web GUI:** Run with `./run_web.sh` or `adk web --port 8000 --allow_origins "*" .`.
