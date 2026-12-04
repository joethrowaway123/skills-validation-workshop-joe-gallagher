"""RAG grounding pipeline for Alaska Department of Snow (ADS) policy documents.

Connects to Google Cloud Vertex AI RAG Engine (`agentplatform.Client.rag`) when
a provisioned corpus is configured or discovered, and seamlessly falls back to
a deduplicated local markdown chunk index when offline or running locally.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

from google.adk.tools import ToolContext

logger = logging.getLogger(__name__)

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
DEFAULT_CORPUS_DISPLAY_NAME = "ads-snow-policies"

# Cached remote corpus resource name ("__NONE__" sentinel prevents repeated lookups)
_REMOTE_CORPUS_CACHE: Optional[str] = None
_NONE_SENTINEL = "__NONE__"


def parse_policy_markdown(content: str, filename: str) -> dict[str, Any]:
    """Parses a policy markdown file into metadata and section chunks."""
    lines = content.splitlines()
    title = filename.replace(".md", "").replace("_", " ").title()
    for line in lines:
        if line.startswith("# "):
            title = line[2:].strip()
            break

    id_match = re.search(r"\*\*Document ID:\*\*\s*`?([A-Za-z0-9_-]+)`?", content)
    cat_match = re.search(r"\*\*Category:\*\*\s*([^\n]+)", content)
    cls_match = re.search(r"\*\*Classification:\*\*\s*([^\n]+)", content)

    doc_id = id_match.group(1).strip() if id_match else filename.replace(".md", "").upper()
    category = cat_match.group(1).strip() if cat_match else "Operations"
    classification = cls_match.group(1).strip() if cls_match else "Internal"

    sections: list[dict[str, str]] = []
    current_title = "Overview"
    current_lines: list[str] = []

    for line in lines:
        if line.startswith("## ") or line.startswith("### "):
            text = "\n".join(current_lines).strip()
            if text:
                sections.append({"title": current_title, "content": text})
            current_title = re.sub(r"^#{2,3}\s*", "", line).strip()
            current_lines = []
        else:
            current_lines.append(line)

    tail = "\n".join(current_lines).strip()
    if tail:
        sections.append({"title": current_title, "content": tail})

    return {
        "id": doc_id,
        "filename": filename,
        "title": title,
        "category": category,
        "classification": classification,
        "sections": sections,
        "content": content,
    }


def load_policy_documents(docs_dir: Optional[Path] = None) -> list[dict[str, Any]]:
    """Loads all ADS policy documents sorted deterministically by Document ID."""
    target_dir = docs_dir or DOCS_DIR
    if not target_dir.exists():
        return []

    seen_ids: set[str] = set()
    docs: list[dict[str, Any]] = []
    for path in sorted(target_dir.glob("*.md")):
        parsed = parse_policy_markdown(path.read_text(encoding="utf-8"), path.name)
        if parsed["id"] not in seen_ids:
            seen_ids.add(parsed["id"])
            docs.append(parsed)

    docs.sort(key=lambda d: d["id"])
    return docs


def get_all_policies_reference(docs_dir: Optional[Path] = None) -> str:
    """Returns all ADS policy markdown concatenated for evaluation judges."""
    docs = load_policy_documents(docs_dir)
    return "\n\n---\n\n".join(d["content"].strip() for d in docs)


def _get_rag_client():
    import agentplatform

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    # Vertex AI RAG Engine is regional (us-west1 avoids us-central1 Spanner capacity limits)
    location = os.environ.get("ADS_RAG_LOCATION", "us-west1")
    return agentplatform.Client(project=project, location=location)


def _resolve_remote_corpus() -> Optional[str]:
    """Resolves a live Vertex AI RAG Engine corpus if configured or already created."""
    global _REMOTE_CORPUS_CACHE

    if os.environ.get("ADS_RAG_OFFLINE") == "1":
        return None

    explicit = os.environ.get("ADS_RAG_CORPUS")
    if explicit:
        return explicit

    if _REMOTE_CORPUS_CACHE is not None:
        return None if _REMOTE_CORPUS_CACHE == _NONE_SENTINEL else _REMOTE_CORPUS_CACHE

    if not os.environ.get("GOOGLE_CLOUD_PROJECT"):
        _REMOTE_CORPUS_CACHE = _NONE_SENTINEL
        return None

    try:
        client = _get_rag_client()
        corpora = client.rag.list_corpora().rag_corpora or []
        for corpus in corpora:
            if corpus.display_name == DEFAULT_CORPUS_DISPLAY_NAME and corpus.name:
                _REMOTE_CORPUS_CACHE = corpus.name
                return corpus.name
    except Exception as exc:
        logger.debug("Vertex AI RAG corpus lookup skipped (%s); using local index.", exc)

    _REMOTE_CORPUS_CACHE = _NONE_SENTINEL
    return None


def _query_local_index(query: str, top_k: int) -> list[dict[str, Any]]:
    """Scores local policy section chunks with weighted keyword matching."""
    docs = load_policy_documents()
    terms = [t.lower() for t in re.findall(r"[A-Za-z0-9_-]+", query) if len(t) > 2]

    scored: list[tuple[int, dict[str, Any]]] = []
    for doc in docs:
        for sec in doc["sections"]:
            haystack_title = f"{doc['id']} {doc['title']} {sec['title']}".lower()
            haystack_body = sec["content"].lower()
            score = 0
            for term in terms:
                if term in haystack_title:
                    score += 4
                body_hits = haystack_body.count(term)
                if body_hits:
                    score += min(body_hits, 5)
            if score > 0:
                scored.append(
                    (
                        score,
                        {
                            "doc_id": doc["id"],
                            "doc_title": doc["title"],
                            "category": doc["category"],
                            "section_title": sec["title"],
                            "text": sec["content"],
                            "score": score,
                        },
                    )
                )

    scored.sort(key=lambda item: item[0], reverse=True)
    if scored:
        return [item[1] for item in scored[:top_k]]

    # Fallback: return the first section of each document if query was broad.
    return [
        {
            "doc_id": d["id"],
            "doc_title": d["title"],
            "category": d["category"],
            "section_title": d["sections"][0]["title"],
            "text": d["sections"][0]["content"],
            "score": 0,
        }
        for d in docs[:top_k]
        if d["sections"]
    ]


def query_ads_policies(
    query: str,
    top_k: int = 4,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Search Alaska Department of Snow (ADS) policy & procedure documents via RAG.

    Uses Google Cloud Vertex AI RAG Engine when a remote `ads-snow-policies`
    corpus is available, and falls back seamlessly to the local grounded ADS
    policy index.

    Args:
        query: Natural language question or policy topic to retrieve.
        top_k: Maximum number of grounded policy passages to return (1-8).
        tool_context: Optional ADK ToolContext for recording session state.

    Returns:
        Formatted grounded excerpts with ADS Document IDs and section titles.
    """
    clamped_k = max(1, min(int(top_k), 8))
    corpus_name = _resolve_remote_corpus()

    if corpus_name:
        try:
            client = _get_rag_client()
            resp = client.rag.retrieve_contexts(
                vertex_rag_store={"rag_corpora": [corpus_name]},
                query={"text": query, "similarity_top_k": clamped_k},
            )
            contexts = resp.contexts.contexts if resp.contexts else []
            if contexts:
                if tool_context and getattr(tool_context, "state", None) is not None:
                    tool_context.state["last_rag_query"] = query
                    tool_context.state["rag_backend"] = f"vertex_ai_rag:{corpus_name}"
                lines = [
                    f"### ADS Policy RAG Results (Vertex AI RAG Engine) for: '{query}'",
                    f"- Corpus: `{corpus_name}`\n",
                ]
                for idx, ctx in enumerate(contexts, 1):
                    src = ctx.source_display_name or ctx.source_uri or "ADS Policy"
                    lines.append(f"**Excerpt {idx} — `{src}`**\n{ctx.text}\n---")
                return "\n".join(lines)
        except Exception as exc:
            logger.warning("Vertex AI RAG query failed (%s); falling back to local index.", exc)

    matches = _query_local_index(query, clamped_k)
    if tool_context and getattr(tool_context, "state", None) is not None:
        tool_context.state["last_rag_query"] = query
        tool_context.state["rag_backend"] = "local_policy_index"
        tool_context.state["last_retrieved_policies"] = [
            f"{m['doc_id']}#{m['section_title']}" for m in matches
        ]

    lines = [
        f"### ADS Policy RAG Results for: '{query}'",
        f"- Grounding Source: ADS Policy Repository (`{len(matches)}` grounded excerpts)\n",
    ]
    for idx, m in enumerate(matches, 1):
        lines.append(
            f"**Excerpt {idx} — [{m['doc_id']}] {m['doc_title']}**\n"
            f"- Section: `{m['section_title']}` ({m['category']})\n"
            f"{m['text']}\n---"
        )
    return "\n".join(lines)


def read_ads_policy(
    doc_id: str,
    section: str = "",
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Read a specific ADS policy document by ID (e.g., ADS-POL-001) or filename.

    Args:
        doc_id: Policy ID such as `ADS-POL-001`, `ADS-POL-002`, `ADS-POL-003`,
            or `ADS-POL-004` (also accepts filename stem).
        section: Optional substring to filter to a specific section heading.
        tool_context: Optional ADK ToolContext.

    Returns:
        Full policy markdown or the requested section.
    """
    target = doc_id.strip().lower()
    for doc in load_policy_documents():
        keys = {
            doc["id"].lower(),
            doc["filename"].lower(),
            Path(doc["filename"]).stem.lower(),
        }
        if target in keys:
            if tool_context and getattr(tool_context, "state", None) is not None:
                tool_context.state["last_read_policy"] = doc["id"]
            if section.strip():
                sec_q = section.strip().lower()
                matched = [
                    s for s in doc["sections"] if sec_q in s["title"].lower()
                ]
                if matched:
                    parts = [
                        f"### [{doc['id']}] {doc['title']} — {s['title']}\n\n{s['content']}"
                        for s in matched
                    ]
                    return "\n\n---\n\n".join(parts)
            return f"### [{doc['id']}] {doc['title']}\n\n{doc['content']}"

    available = ", ".join(d["id"] for d in load_policy_documents())
    return f"Policy '{doc_id}' not found. Available ADS policies: {available}."


def list_ads_policies(tool_context: Optional[ToolContext] = None) -> str:
    """List all official Alaska Department of Snow (ADS) policy documents."""
    docs = load_policy_documents()
    corpus = _resolve_remote_corpus()
    mode = f"Vertex AI RAG Engine (`{corpus}`)" if corpus else "Local Grounded Policy Index"

    if tool_context and getattr(tool_context, "state", None) is not None:
        tool_context.state["rag_backend"] = mode

    lines = [
        "### Alaska Department of Snow — Official Policy Catalog",
        f"- Active RAG Backend: {mode}\n",
    ]
    for d in docs:
        sec_titles = ", ".join(s["title"] for s in d["sections"][:4])
        lines.append(
            f"- **[{d['id']}] {d['title']}** ({d['category']})\n"
            f"  - File: `docs/{d['filename']}` | Sections: {sec_titles}"
        )
    return "\n".join(lines)


def provision_vertex_rag_corpus(
    bucket_name: Optional[str] = None,
    display_name: str = DEFAULT_CORPUS_DISPLAY_NAME,
) -> dict[str, Any]:
    """Uploads local ADS docs to GCS and creates/populates a Vertex AI RAG corpus.

    Intended to be invoked explicitly via `setup_rag_corpus.py`.
    """
    from agentplatform._genai import types as ap_types
    from google.cloud import storage

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise RuntimeError("GOOGLE_CLOUD_PROJECT must be set to provision Vertex AI RAG.")
    location = os.environ.get("ADS_RAG_LOCATION", "us-central1")
    target_bucket = bucket_name or f"{project}-ads-snow-policies"

    storage_client = storage.Client(project=project)
    bucket = storage_client.bucket(target_bucket)
    if not bucket.exists():
        bucket = storage_client.create_bucket(target_bucket, location=location)

    uploaded: list[str] = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        blob = bucket.blob(f"ads_policies/{path.name}")
        blob.upload_from_filename(str(path), content_type="text/markdown")
        uploaded.append(f"gs://{target_bucket}/ads_policies/{path.name}")

    rag_client = _get_rag_client()
    existing = [
        c
        for c in (rag_client.rag.list_corpora().rag_corpora or [])
        if c.display_name == display_name
    ]
    if existing:
        corpus = existing[0]
        created = False
    else:
        corpus = rag_client.rag.create_corpus(
            rag_corpus=ap_types.RagCorpus(
                display_name=display_name,
                description="Alaska Department of Snow winter storm policies and procedures.",
            )
        )
        created = True

    rag_client.rag.import_files(
        name=corpus.name,
        import_config={
            "gcs_source": {"uris": [f"gs://{target_bucket}/ads_policies/"]},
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

    global _REMOTE_CORPUS_CACHE
    _REMOTE_CORPUS_CACHE = corpus.name

    return {
        "corpus_name": corpus.name,
        "display_name": display_name,
        "created": created,
        "gcs_bucket": target_bucket,
        "uploaded_uris": uploaded,
    }
