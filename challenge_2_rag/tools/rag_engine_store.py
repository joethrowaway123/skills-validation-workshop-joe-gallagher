"""Google Cloud Vertex AI RAG Engine Data Store Integration for Challenge 2.

Connects to Google Cloud Vertex AI RAG Engine (`agentplatform.Client.rag`) and
Google Cloud Storage (`gs://<project>-rag-docs/docs/`) for real corpus management
and semantic vector retrieval, with a deduplicated local fallback when offline.
"""

import logging
import os
import re
from typing import Any, Dict, List, Optional

from google.adk.tools import ToolContext

try:
    from .gcs_utils import (
        get_default_bucket_name,
        get_unique_local_documents,
        upload_docs_to_gcs_bucket,
    )
except (ImportError, ValueError):
    from tools.gcs_utils import (
        get_default_bucket_name,
        get_unique_local_documents,
        upload_docs_to_gcs_bucket,
    )

logger = logging.getLogger(__name__)

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "local-project")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
DEFAULT_CORPUS_DISPLAY_NAME = "novacorp-enterprise-knowledge"
DEFAULT_CORPUS_RESOURCE = (
    f"projects/{PROJECT_ID}/locations/{LOCATION}/ragCorpora/novacorp-local-fallback"
)

# Cache resolved corpus resource names by display_name to avoid repeated list_corpora calls
_CORPUS_CACHE: Dict[str, str] = {}

# Deduplicated local fallback store (used only if Vertex AI RAG Engine is unreachable)
_LOCAL_FALLBACK_STORES: Dict[str, Dict[str, Any]] = {}


def _get_rag_client():
    """Returns an initialized agentplatform client for Vertex AI RAG Engine."""
    import agentplatform

    project = os.environ.get("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", LOCATION)
    return agentplatform.Client(project=project, location=location)


def _init_local_fallback_store() -> Dict[str, Dict[str, Any]]:
    """Initializes deduplicated local chunks as an offline fallback."""
    if DEFAULT_CORPUS_DISPLAY_NAME not in _LOCAL_FALLBACK_STORES:
        unique_docs = get_unique_local_documents()
        chunks: List[Dict[str, Any]] = []
        for doc in unique_docs:
            for sec in doc.get("sections", []):
                chunks.append(
                    {
                        "doc_id": doc["id"],
                        "doc_title": doc["title"],
                        "category": doc["category"],
                        "section_title": sec["title"],
                        "text": sec["content"],
                    }
                )

        _LOCAL_FALLBACK_STORES[DEFAULT_CORPUS_DISPLAY_NAME] = {
            "name": DEFAULT_CORPUS_DISPLAY_NAME,
            "display_name": "NovaCorp Enterprise Knowledge RAG Data Store",
            "tool": "Vertex AI RAG Engine (Offline Local Fallback)",
            "corpus_resource": os.environ.get("RAG_CORPUS_NAME", DEFAULT_CORPUS_RESOURCE),
            "chunks": chunks,
            "document_count": len(unique_docs),
            "status": "ACTIVE",
        }
    return _LOCAL_FALLBACK_STORES


def resolve_rag_corpus_name(display_name: str = DEFAULT_CORPUS_DISPLAY_NAME) -> str:
    """Resolves the active Vertex AI RAG Engine corpus resource name.

    Checks `RAG_CORPUS_NAME` env var first, then `_CORPUS_CACHE`, then queries
    `agentplatform.Client.rag.list_corpora()`, falling back to `DEFAULT_CORPUS_RESOURCE`.
    """
    env_corpus = os.environ.get("RAG_CORPUS_NAME")
    if env_corpus:
        return env_corpus

    if display_name in _CORPUS_CACHE:
        return _CORPUS_CACHE[display_name]

    try:
        client = _get_rag_client()
        resp = client.rag.list_corpora()
        corpora = resp.rag_corpora or []
        for corpus in corpora:
            if corpus.display_name == display_name and corpus.name:
                _CORPUS_CACHE[display_name] = corpus.name
                return corpus.name
        if corpora and corpora[0].name:
            _CORPUS_CACHE[display_name] = corpora[0].name
            return corpora[0].name
    except Exception as exc:
        logger.warning("Could not list Vertex AI RAG corpora (%s); using default.", exc)

    return DEFAULT_CORPUS_RESOURCE


def create_rag_data_store(
    store_name: str = DEFAULT_CORPUS_DISPLAY_NAME,
    display_name: Optional[str] = None,
    tool_type: str = "rag_engine",
    description: Optional[str] = None,
    gcs_bucket: Optional[str] = None,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Creates or connects to a Google Cloud Vertex AI RAG Engine corpus and imports docs from GCS.

    Args:
        store_name: Identifier / display name for the RAG corpus (defaults to 'novacorp-enterprise-knowledge').
        display_name: Optional human-readable display name (defaults to store_name).
        tool_type: Google Cloud RAG backend ('rag_engine').
        description: Description of the corpus.
        gcs_bucket: Optional GCS bucket containing docs under `docs/` to import.
        tool_context: ToolContext providing session state access.

    Returns:
        Confirmation message with the Vertex AI RAG Engine corpus resource name and indexed file count.
    """
    target_display_name = display_name or store_name
    bucket_name = gcs_bucket or get_default_bucket_name()
    corpus_desc = description or (
        "NovaCorp Technologies enterprise policies, IT security, cloud architecture, SLAs, and product catalog."
    )

    try:
        from agentplatform._genai import types as ap_types

        client = _get_rag_client()
        existing = [
            c
            for c in (client.rag.list_corpora().rag_corpora or [])
            if c.display_name in (store_name, target_display_name)
        ]

        if existing:
            corpus = existing[0]
            action_verb = "Connected to existing"
        else:
            corpus = client.rag.create_corpus(
                rag_corpus=ap_types.RagCorpus(
                    display_name=target_display_name,
                    description=corpus_desc,
                )
            )
            action_verb = "Created"
            # Sync local docs to GCS and import into the new corpus
            upload_docs_to_gcs_bucket(bucket_name)
            client.rag.import_files(
                name=corpus.name,
                import_config={
                    "gcs_source": {"uris": [f"gs://{bucket_name}/docs/"]},
                    "rag_file_transformation_config": {
                        "rag_file_chunking_config": {
                            "fixed_length_chunking": {
                                "chunk_size": 512,
                                "chunk_overlap": 100,
                            }
                        }
                    },
                },
            )

        corpus_name = corpus.name
        _CORPUS_CACHE[store_name] = corpus_name
        _CORPUS_CACHE[target_display_name] = corpus_name

        rag_files = client.rag.list_files(name=corpus_name).rag_files or []
        file_names = [f.display_name for f in rag_files if f.display_name]

        if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
            tool_context.state["active_rag_store"] = store_name
            tool_context.state["active_rag_corpus"] = corpus_name

        return (
            f"✅ {action_verb} Google Cloud Vertex AI RAG Engine corpus '{target_display_name}'.\n"
            f"- **Resource Name:** `{corpus_name}`\n"
            f"- **GCS Source:** `gs://{bucket_name}/docs/`\n"
            f"- **Status:** `ACTIVE`\n"
            f"- **Indexed Files ({len(file_names)}):** {', '.join(file_names) if file_names else 'None'}"
        )
    except Exception as exc:
        logger.warning("Vertex AI RAG Engine create_rag_data_store fallback: %s", exc)
        stores = _init_local_fallback_store()
        fallback_chunks = stores[DEFAULT_CORPUS_DISPLAY_NAME]["chunks"]
        stores[store_name] = {
            "name": store_name,
            "display_name": target_display_name,
            "tool": f"Vertex AI RAG Engine ({tool_type} offline fallback)",
            "corpus_resource": DEFAULT_CORPUS_RESOURCE,
            "chunks": fallback_chunks,
            "document_count": stores[DEFAULT_CORPUS_DISPLAY_NAME]["document_count"],
            "status": "ACTIVE",
        }
        if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
            tool_context.state["active_rag_store"] = store_name
            tool_context.state["active_rag_corpus"] = DEFAULT_CORPUS_RESOURCE

        return (
            f"⚠️ Vertex AI RAG Engine API unavailable ({exc}); initialized local fallback store '{store_name}'.\n"
            f"- **Resource Name:** `{DEFAULT_CORPUS_RESOURCE}`\n"
            f"- **Status:** `ACTIVE`\n"
            f"- **Indexed Chunks:** {len(fallback_chunks)}"
        )


def query_rag_data_store(
    query: str,
    store_name: str = DEFAULT_CORPUS_DISPLAY_NAME,
    top_k: int = 5,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Queries the live Google Cloud Vertex AI RAG Engine corpus for grounded semantic chunks.

    Args:
        query: Natural language question or search query.
        store_name: RAG corpus display name or resource name (defaults to 'novacorp-enterprise-knowledge').
        top_k: Maximum number of relevant chunks to retrieve.
        tool_context: ToolContext providing session state access.

    Returns:
        Formatted semantic retrieval results with source files, relevance scores, and text chunks.
    """
    corpus_name = (
        store_name
        if store_name.startswith("projects/")
        else resolve_rag_corpus_name(store_name)
    )

    try:
        client = _get_rag_client()
        response = client.rag.retrieve_contexts(
            vertex_rag_store={"rag_corpora": [corpus_name]},
            query={"text": query, "similarity_top_k": top_k},
        )
        contexts = response.contexts.contexts if response.contexts else []

        if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
            tool_context.state["last_rag_query"] = query
            tool_context.state["active_rag_corpus"] = corpus_name
            tool_context.state["last_retrieved_docs"] = [
                c.source_display_name or c.source_uri or "unknown"
                for c in (contexts or [])
            ]

        if not contexts:
            return (
                f"No matching passages found in Vertex AI RAG Engine corpus `{corpus_name}` "
                f"for query '{query}'."
            )

        output = [
            f"### Vertex AI RAG Engine Query Results: '{query}'",
            f"- **Corpus Resource:** `{corpus_name}`",
            f"- **Matched Chunks:** {len(contexts)}\n",
        ]
        for i, ctx in enumerate(contexts, 1):
            source_name = ctx.source_display_name or ctx.source_uri or "Enterprise Document"
            score_str = f"{ctx.score:.4f}" if ctx.score is not None else "N/A"
            output.append(
                f"**Chunk {i} — `{source_name}` (distance/score: {score_str})**\n"
                f"{ctx.text}\n"
                f"---\n"
            )
        return "\n".join(output)
    except Exception as exc:
        logger.warning("Vertex AI RAG Engine query fallback: %s", exc)
        return _query_local_fallback(query=query, store_name=store_name, top_k=top_k, tool_context=tool_context)


def _query_local_fallback(
    query: str,
    store_name: str,
    top_k: int,
    tool_context: Optional[ToolContext],
) -> str:
    """Deduplicated local keyword fallback when Vertex AI RAG Engine API is unreachable."""
    stores = _init_local_fallback_store()
    store = stores.get(store_name) or stores[DEFAULT_CORPUS_DISPLAY_NAME]
    chunks = store.get("chunks", [])
    query_terms = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]

    scored = []
    for chunk in chunks:
        text_lower = (
            chunk["doc_title"] + " " + chunk["section_title"] + " " + chunk["text"]
        ).lower()
        score = 0
        for term in query_terms:
            count = text_lower.count(term)
            if count > 0:
                score += count * (3 if term in chunk["section_title"].lower() else 1)
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    matches = [c for _, c in scored[:top_k]]
    if not matches and chunks:
        matches = chunks[:top_k]

    if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
        tool_context.state["last_rag_query"] = query
        tool_context.state["last_retrieved_docs"] = [
            f"{m['doc_id']}#{m['section_title']}" for m in matches
        ]

    output = [
        f"### RAG Data Store Query Results (Local Fallback): '{query}'",
        f"- **Store:** `{store['display_name']}`",
        f"- **Resource:** `{store['corpus_resource']}`\n",
    ]
    for i, m in enumerate(matches, 1):
        output.append(
            f"**Chunk {i} — [{m['doc_id']}] {m['doc_title']}**\n"
            f"- **Section:** `{m['section_title']}` | **Category:** {m['category']}\n"
            f"- **Grounded Context:**\n{m['text']}\n"
            f"---\n"
        )
    return "\n".join(output)


def list_rag_data_stores(
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Lists all configured Google Cloud Vertex AI RAG Engine corpora in the current project."""
    project = os.environ.get("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
    location = os.environ.get("GOOGLE_CLOUD_LOCATION", LOCATION)

    try:
        client = _get_rag_client()
        corpora = client.rag.list_corpora().rag_corpora or []

        if not corpora:
            stores = _init_local_fallback_store()
            output = [
                f"### RAG Data Stores (Local Fallback — no remote corpora in `{project}`/`{location}` yet):\n"
            ]
            for s in stores.values():
                output.append(
                    f"- **Store Name:** `{s['name']}`\n"
                    f"  - **Display Name:** {s['display_name']}\n"
                    f"  - **Status:** `{s['status']}`\n"
                    f"  - **Documents:** {s['document_count']}\n"
                )
            return "\n".join(output)

        output = [
            f"### Google Cloud Vertex AI RAG Engine Corpora in `{project}` (`{location}`):\n"
        ]
        for c in corpora:
            files = client.rag.list_files(name=c.name).rag_files or []
            file_list = ", ".join(f.display_name for f in files if f.display_name)
            status = getattr(getattr(c, "corpus_status", None), "state", "ACTIVE")
            output.append(
                f"- **Display Name:** `{c.display_name}`\n"
                f"  - **Resource URI:** `{c.name}`\n"
                f"  - **Status:** `{status}`\n"
                f"  - **Indexed Files ({len(files)}):** {file_list or 'None'}\n"
            )

        if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
            tool_context.state["active_rag_corpus"] = corpora[0].name

        return "\n".join(output)
    except Exception as exc:
        logger.warning("Vertex AI RAG Engine list_rag_data_stores fallback: %s", exc)
        stores = _init_local_fallback_store()
        output = [
            f"### RAG Data Stores (Local Fallback) in `{project}` (`{location}`):\n"
        ]
        for s in stores.values():
            output.append(
                f"- **Store Name:** `{s['name']}`\n"
                f"  - **Display Name:** {s['display_name']}\n"
                f"  - **Resource URI:** `{s['corpus_resource']}`\n"
                f"  - **Documents:** {s['document_count']} | **Chunks:** {len(s['chunks'])}\n"
            )
        return "\n".join(output)
