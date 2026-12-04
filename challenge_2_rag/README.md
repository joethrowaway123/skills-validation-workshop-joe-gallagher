# Challenge 2 — Enterprise RAG & Live Google Search

Multi-agent Google ADK system (**NovaCorp Knowledge Hub**) that routes queries between **private enterprise knowledge** and **live Google Search** using `AgentTool`.

## Key Notes (RAG Grounding)

- **Live Google Cloud Vertex AI RAG Engine:** Private knowledge queries are served from a real **Google Cloud Vertex AI RAG Engine** corpus (`novacorp-enterprise-knowledge`) backed by Google Cloud Storage (`gs://<project>-rag-docs/docs/`), using ADK's `VertexAiRagRetrieval` tool (`agents/doc_search_agent.py`) and `agentplatform.Client.rag` (`tools/rag_engine_store.py`).
- **Role of local `docs/*.md` files:** The 5 synthetic markdown files in `docs/` (`POL-2026-V3`, `SEC-2026-V4`, `ARCH-2026-V2`, `FAQ-2026-V1`, `PROD-2026-V1`) are **source seed documents** uploaded to GCS and imported into the Vertex AI RAG Engine corpus during setup (`--sync-gcs` / `create_rag_data_store`). They are only used locally as an offline fallback when Vertex AI RAG Engine is unreachable (such as during offline unit tests).
- **Hybrid grounding via `AgentTool`:** Wrapping `doc_search_agent` (`VertexAiRagRetrieval`) and `basic_search_agent` (`google_search`) as `AgentTool`s lets `rag_coordinator` combine private RAG and live web search in a single turn without hitting Gemini's single-built-in-tool limit.

## Architecture

```mermaid
flowchart TD
    User([User]) --> Coord[rag_coordinator]
    Coord -->|Private RAG| DocSearch[doc_search_agent<br/>VertexAiRagRetrieval]
    Coord -->|Live Web| WebSearch[basic_search_agent<br/>google_search]
    Coord -->|Multi-doc Synthesis| DocSum[doc_summarizer_agent]

    DocSearch --> VertexRAG[(Google Cloud Vertex AI RAG Engine<br/>novacorp-enterprise-knowledge)]
    DocSum --> VertexRAG
    WebSearch --> Google[(Google Search)]
```

## Screenshot

- [`screenshots/sample.png`](./screenshots/sample.png) — ADK Web UI demonstrating a hybrid query combining NovaCorp's internal home office stipend (`POL-2026-V3`, $1,200/year) with live Google Search standing desk pricing.

## Run & Test

```bash
# ADK Web UI (this challenge only)
./run_web.sh 2

# CLI showcase / interactive chat
python3 challenge_2_rag/main.py
python3 challenge_2_rag/main.py --interactive

# Sync seed docs to GCS bucket (corpus setup)
python3 challenge_2_rag/main.py --sync-gcs <YOUR_BUCKET_NAME>

# Unit tests
python3 challenge_2_rag/test_challenge2.py
```

**Sample prompts:**
- *Private RAG:* `"What are NovaCorp's rules on parental leave and home office stipends?"`
- *Hybrid:* `"Check NovaCorp's home office allowance in POL-2026-V3, then search Google for current standing desk prices to see if it covers one."`
