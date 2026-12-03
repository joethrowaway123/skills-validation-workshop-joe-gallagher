# Challenge 2: Enterprise RAG Agent with Vertex AI RAG Engine & Google Search

## Overview

This project implements a multi-agent **Retrieval-Augmented Generation (RAG) + Live Google Search** system using Google's **Agent Development Kit (`google-adk`)** and Gemini (`gemini-2.5-flash`) on Google Cloud Vertex AI.

### Case Study: NovaCorp Technologies Knowledge Hub
The agent routes user inquiries between:
- **Private Enterprise Knowledge** via **Google Cloud Vertex AI RAG Engine** (`novacorp-enterprise-knowledge` corpus populated from Google Cloud Storage `gs://qwiklabs-gcp-01-ee1df2eabe3f-rag-docs/docs/`) across five corporate documents:
  1. **Company Policies & Benefits** (`POL-2026-V3`): Remote work allowances, parental leave, PTO, expense per diems, code of conduct.
  2. **IT Security Protocols** (`SEC-2026-V4`): FIDO2 MFA hardware keys, password policies, data tiers, incident SLAs.
  3. **Cloud Architecture Guidelines** (`ARCH-2026-V2`): Multi-region GCP standards, GCS bucket security and lifecycle policies, CI/CD canaries, DR targets (RTO $\le 30$ min, RPO $\le 5$ min).
  4. **Customer Support & SLAs** (`FAQ-2026-V1`): Enterprise Premier 15-minute P0 response SLA, 99.99% uptime guarantees, 30-day money-back guarantee, cryptographic data shredding.
  5. **Product Specifications & Pricing** (`PROD-2026-V1`): NovaAI Engine, NovaShield Zero Trust Gateway, NovaData Stream pricing and token rates.
- **Public Internet Knowledge** via **Google Search** (`google.adk.tools.google_search`) when live, external, or market information is needed.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([User Inquiry]) --> RagCoordinator[Root Router: rag_coordinator<br/>google-adk Agent]

    subgraph SubAgents ["Specialized Grounding Sub-Agents (AgentTool)"]
        DocSearch[doc_search_agent<br/>VertexAiRagRetrieval]
        WebSearch[basic_search_agent<br/>google_search]
        DocSum[doc_summarizer_agent<br/>Multi-doc Synthesis]
    end

    subgraph CloudGrounding ["Google Cloud & Web Grounding Backends"]
        VertexRAG["Vertex AI RAG Engine Corpus<br/>novacorp-enterprise-knowledge"]
        GCS["Google Cloud Storage Bucket<br/>gs://qwiklabs-gcp-01-ee1df2eabe3f-rag-docs/docs/"]
        GoogleIndex["Live Google Search Index"]
    end

    subgraph DirectTools ["Datastore & Document Tools"]
        StoreTools["create_rag_data_store / query_rag_data_store / list_rag_data_stores"]
        DocTools["read_document / list_documents_catalog / fetch_gcs_document"]
    end

    RagCoordinator -->|Private RAG| DocSearch
    RagCoordinator -->|Live Web| WebSearch
    RagCoordinator -->|Policy Comparison| DocSum
    RagCoordinator --> StoreTools & DocTools

    DocSearch -->|Semantic Vector Retrieval| VertexRAG
    GCS -->|Import Files| VertexRAG
    WebSearch -->|Real-Time Grounding| GoogleIndex
    DocSum --> StoreTools & DocTools

    RagCoordinator --> GroundedResponse([Synthesized Grounded Response with Citations])
```

---

## File Structure

```text
challenge_2_rag/
├── __init__.py                   # Package exports
├── README.md                     # Architectural and usage documentation
├── agent.py                      # ADK discovery entrypoint (root_agent & agent)
├── main.py                       # Automated showcase and interactive CLI runner
├── test_challenge2.py            # Automated test suite
├── agents/
│   ├── __init__.py
│   ├── rag_agent.py              # Root router coordinating sub-agents via AgentTool
│   ├── doc_search_agent.py       # Private search sub-agent (VertexAiRagRetrieval)
│   ├── basic_search_agent.py     # Live web search sub-agent (google_search)
│   └── doc_summarizer_agent.py   # Multi-document comparison & synthesis sub-agent
├── tools/
│   ├── __init__.py
│   ├── rag_engine_store.py       # Vertex AI RAG Engine corpus management & retrieval
│   ├── rag_tools.py              # Document reader, catalog, GCS fetch, RAG exports
│   └── gcs_utils.py              # Markdown parser, deduplication, and GCS sync
└── docs/                         # Enterprise documentation synced to GCS & RAG Engine
    ├── company_policies.md
    ├── it_security_protocols.md
    ├── cloud_architecture_guidelines.md
    ├── customer_support_faq.md
    └── product_catalog.md
```

---

## How Requirements Are Fulfilled

| Requirement | Implementation Component | Details |
| :--- | :--- | :--- |
| **Google Cloud RAG Datastore** | `tools/rag_engine_store.py`, GCS `gs://<project>-rag-docs/docs/` | Uses real **Google Cloud Vertex AI RAG Engine** (`agentplatform.Client.rag`) with corpus `novacorp-enterprise-knowledge` (`projects/qwiklabs-gcp-01-ee1df2eabe3f/locations/us-central1/ragCorpora/3394750946851422208`) populated from GCS. |
| **Private Search Sub-Agent** | `agents/doc_search_agent.py` | Grounded directly via ADK's `VertexAiRagRetrieval` tool (`retrieve_enterprise_docs`) against the live Vertex AI RAG Engine corpus. |
| **Google Search Sub-Agent** | `agents/basic_search_agent.py` | Grounded via ADK's `google_search` tool for live public internet queries. |
| **Policy Synthesis Sub-Agent** | `agents/doc_summarizer_agent.py` | Uses `query_rag_data_store`, `read_document`, and `list_documents_catalog` for multi-document comparisons. |
| **Root Routing Agent** | `agents/rag_agent.py`, `agent.py` | `rag_coordinator` wraps the specialized sub-agents in `AgentTool` so it can route private, public, or hybrid queries in a single turn without hitting Gemini's single-built-in-tool limit. |
| **Session State Tracking** | `ToolContext` integration | Logs `search_history`, `last_retrieved_docs`, `last_read_doc`, `active_rag_corpus`, `last_rag_query`, and `gcs_last_read` in session state. |
| **Agent Playground Integration** | `agent.py`, root `run_web.sh` | Discovered by `adk web` as `challenge_2_rag` in the Agent Playground dropdown. |

---

## How to Run & Test Challenge 2

### 1. Test in ADK Web GUI (Agent Playground)
Start the ADK web server from the repository root:
```bash
cd ~/skills-validation-workshop-joe-gallagher
./run_web.sh
```
1. In Cloud Shell, click **Web Preview** (top right) $\rightarrow$ **Preview on port 8000**.
2. Select **`challenge_2_rag`** from the agent dropdown.
3. Test sample queries:
   - **Private RAG:** *"What are NovaCorp's rules regarding parental leave and home office stipends?"*
   - **Live Google Search:** *"Search Google for what FIDO2 WebAuthn hardware security keys are and list two popular vendors."*
   - **Hybrid (Private RAG + Google Search):** *"First, check NovaCorp's annual home office equipment allowance in POL-2026-V3. Then search Google for current ergonomic standing desk prices to see if the allowance covers one."*
4. Capture screenshots of the tool routing events and grounded response for submission.

### 2. Automated Test Suite
Run the test suite verifying document deduplication, Vertex AI RAG corpus resolution/querying, agent hierarchy, and discovery exports:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/test_challenge2.py
```

### 3. Automated CLI Showcase
Run the end-to-end 3-turn showcase (Private RAG, Google Search, Hybrid):
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py
```

### 4. Interactive CLI Chat Mode
Chat with the RAG coordinator directly in your terminal:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py --interactive
```

### 5. Sync Documentation to Google Cloud Storage (GCS) Bucket
Upload the documentation library to a GCS bucket:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_2_rag/main.py --sync-gcs <YOUR_BUCKET_NAME>
```
