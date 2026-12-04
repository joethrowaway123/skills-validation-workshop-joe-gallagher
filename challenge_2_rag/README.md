# Challenge 2 — Enterprise RAG & Live Google Search

A multi-agent Google ADK system (**NovaCorp Knowledge Hub**) that routes between **private enterprise documents** (Vertex AI RAG Engine + GCS) and **live Google Search** using `AgentTool`.

## Architecture

```mermaid
flowchart TD
    User([User]) --> Coord[rag_coordinator]
    Coord -->|Private RAG| DocSearch[doc_search_agent<br/>VertexAiRagRetrieval]
    Coord -->|Live Web| WebSearch[basic_search_agent<br/>google_search]
    Coord -->|Multi-doc Synthesis| DocSum[doc_summarizer_agent]

    DocSearch --> VertexRAG[(Vertex AI RAG Engine<br/>novacorp-enterprise-knowledge)]
    WebSearch --> Google[(Google Search)]
```

Wrapping each grounded sub-agent in `AgentTool` lets `rag_coordinator` combine private RAG retrieval and live Google Search in a single turn without hitting Gemini's single-built-in-tool limit. When offline or when no remote corpus is provisioned, `tools/rag_engine_store.py` falls back cleanly to the deduplicated local markdown docs in `docs/`.

## Key Files

- `agent.py` / `__init__.py` — ADK discovery entry point (`root_agent`)
- `agents/` — `rag_agent.py` (root router), `doc_search_agent.py` (`VertexAiRagRetrieval`), `basic_search_agent.py` (`google_search`), `doc_summarizer_agent.py`
- `tools/` — `rag_engine_store.py`, `rag_tools.py`, `gcs_utils.py`
- `docs/` — 5 synthetic NovaCorp markdown documents (`POL`, `SEC`, `ARCH`, `FAQ`, `PROD`)
- `main.py` — 3-turn showcase, interactive CLI, and `--sync-gcs` helper
- `test_challenge2.py` — offline unit tests

## Run Standalone

```bash
# ADK Web UI (this challenge only)
./run_web.sh 2

# CLI showcase / interactive chat
python3 challenge_2_rag/main.py
python3 challenge_2_rag/main.py --interactive

# Optional: upload docs/ to a GCS bucket
python3 challenge_2_rag/main.py --sync-gcs <YOUR_BUCKET_NAME>

# Offline tests (no LLM calls)
python3 challenge_2_rag/test_challenge2.py
```

### Sample Demo Prompts
- **Private RAG:** *"What are NovaCorp's rules on parental leave and home office stipends?"*
- **Live Search:** *"Search Google for what FIDO2 WebAuthn hardware keys are and list two popular vendors."*
- **Hybrid:** *"Check NovaCorp's home office allowance in POL-2026-V3, then search Google for current standing desk prices to see if it covers one."*
