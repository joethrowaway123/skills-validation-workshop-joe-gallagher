# Challenge 2: Enterprise RAG Agent with Document Storage & Grounded Retrieval

## Overview

This project implements an enterprise-grade **Retrieval-Augmented Generation (RAG)** Agent using Google's **Agent Development Kit (`google-adk`)** and Gemini (`gemini-2.5-flash`) on Google Cloud Vertex AI.

### Case Study: NovaCorp Technologies Knowledge Hub
The agent serves as an intelligent internal knowledge assistant for **NovaCorp Technologies**, retrieving and synthesizing verified facts from a corporate documentation library across five critical domains:
1. **Company Policies & Benefits** (`POL-2026-V3`): Remote work allowances, parental leave, PTO, expense per diems, code of conduct.
2. **IT Security Protocols** (`SEC-2026-V4`): FIDO2 MFA hardware keys, password policies, data tiers, incident SLAs.
3. **Cloud Architecture Guidelines** (`ARCH-2026-V2`): Multi-region GCP standards, GCS bucket security and lifecycle policies, CI/CD canaries, DR targets (RTO $\le 30$ min, RPO $\le 5$ min).
4. **Customer Support & SLAs** (`FAQ-2026-V1`): Enterprise Premier 15-minute P0 response SLA, 99.99% uptime guarantees, 30-day money-back guarantee, cryptographic data shredding.
5. **Product Specifications & Pricing** (`PROD-2026-V1`): NovaAI Engine, NovaShield Zero Trust Gateway, NovaData Stream pricing and token rates.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([User Inquiries & Queries]) --> RagCoordinator[RAG Coordinator Agent<br/>google-adk LlmAgent]

    subgraph KnowledgeStore ["Enterprise Document Repository / GCS Bucket"]
        POL["POL-2026-V3: company_policies.md"]
        SEC["SEC-2026-V4: it_security_protocols.md"]
        ARCH["ARCH-2026-V2: cloud_architecture_guidelines.md"]
        FAQ["FAQ-2026-V1: customer_support_faq.md"]
        PROD["PROD-2026-V1: product_catalog.md"]
        GCS["Google Cloud Storage Bucket<br/>(gs://bucket/docs/*)"]
    end

    subgraph ToolingAndIndex ["ADK RAG Tools & Indexing Engine"]
        SearchTool["search_knowledge_base<br/>• Keyword + Semantic match<br/>• Relevance scoring<br/>• Section extraction"]
        ReadTool["read_document<br/>• Document ID / filename<br/>• Section-level extraction"]
        CatalogTool["list_documents_catalog<br/>• Metadata & domain filtering"]
        GCSTool["fetch_gcs_document / upload_docs_to_gcs_bucket<br/>• Cloud Storage bucket reader & sync"]
    end

    subgraph SpecializedAgents ["ADK Agent Hierarchy"]
        RagCoordinator -->|Deep Search & Lookups| DocSearchAgent[Document Search Specialist]
        RagCoordinator -->|Multi-doc Synthesis| DocSumAgent[Policy Comparison Specialist]
    end

    subgraph SessionStateTracking ["Shared Session State"]
        StateData["• search_history<br/>• last_retrieved_docs<br/>• last_read_doc<br/>• gcs_last_read"]
    end

    RagCoordinator --> SearchTool & ReadTool & CatalogTool & GCSTool
    DocSearchAgent --> SearchTool & ReadTool & CatalogTool
    DocSumAgent --> SearchTool & ReadTool & CatalogTool

    SearchTool & ReadTool & CatalogTool --> POL & SEC & ARCH & FAQ & PROD
    GCSTool --> GCS

    SearchTool -.->|Track Queries & Excerpts| StateData
    ReadTool -.->|Track Document Reads| StateData

    RagCoordinator --> GroundedResponse([Grounded Response with Explicit Document & Section Citations])
```

---

## File Structure

```text
challenge-2-rag/
├── __init__.py                 # Package exports
├── README.md                   # Comprehensive architectural and usage documentation
├── agent.py                    # ADK discovery entrypoint (root_agent & agent)
├── main.py                     # Automated showcase and interactive CLI runner
├── test_challenge2.py          # Automated test suite (100% passing)
├── agents/
│   ├── __init__.py
│   ├── rag_agent.py            # Root RAG Coordinator with strict citation rules & tools
│   ├── doc_search_agent.py     # Specialist sub-agent for deep document retrieval
│   └── doc_summarizer_agent.py # Specialist sub-agent for policy synthesis & executive summaries
├── tools/
│   ├── __init__.py
│   ├── rag_tools.py            # search_knowledge_base, read_document, list_documents_catalog, fetch_gcs_document
│   └── gcs_utils.py            # Document loading, markdown section parsing, GCS bucket sync
└── docs/                       # Synthetic Enterprise Documentation Library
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
   - *"What are the rules regarding parental leave and home office stipends?"*
   - *"What are the mandatory requirements for MFA authentication and what are the lifecycle transition rules for Google Cloud Storage (GCS) buckets?"*
   - *"What is the response time SLA for P0 issues under Enterprise Premier support, and what is the base monthly pricing for NovaAI Engine?"*
4. Take screenshots of the chat responses, tool invocations, and session inspector for submission.

### 2. Automated Test Suite
Run the test suite verifying document parsing, tool execution, state tracking, and discovery exports:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/test_challenge2.py
```

### 3. Automated CLI Showcase
Run the end-to-end multi-query showcase with live session state inspection:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py
```

### 4. Interactive CLI Chat Mode
Chat with the RAG agent directly in your terminal:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py --interactive
```

### 5. Sync Documentation to Google Cloud Storage (GCS) Bucket (Optional)
If you create a GCS bucket (e.g. `gs://my-docs-bucket-name`), sync the synthetic documentation library to it with:
```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge-2-rag/main.py --sync-gcs <YOUR_BUCKET_NAME>
```
