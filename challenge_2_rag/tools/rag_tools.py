"""RAG Retrieval and Document Search Tools for Challenge 2."""

from typing import Optional
from google.adk.tools import ToolContext

try:
    from .gcs_utils import (
        fetch_from_gcs_bucket,
        get_unique_local_documents,
        load_local_documents,
    )
    from .rag_engine_store import (
        create_rag_data_store,
        list_rag_data_stores,
        query_rag_data_store,
    )
except (ImportError, ValueError):
    from tools.gcs_utils import (
        fetch_from_gcs_bucket,
        get_unique_local_documents,
        load_local_documents,
    )
    from tools.rag_engine_store import (
        create_rag_data_store,
        list_rag_data_stores,
        query_rag_data_store,
    )

__all__ = [
    "read_document",
    "list_documents_catalog",
    "fetch_gcs_document",
    "create_rag_data_store",
    "query_rag_data_store",
    "list_rag_data_stores",
]


def read_document(
    document_id_or_name: str,
    section_title: Optional[str] = None,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Retrieves full text or a specific section of a document by ID or filename.

    Args:
        document_id_or_name: The Document ID (e.g. 'POL-2026-V3', 'SEC-2026-V4') or filename (e.g. 'company_policies.md').
        section_title: Optional specific section title to extract (e.g. '1. Remote Work & Flexible Hours Policy').
        tool_context: ToolContext providing session state access.

    Returns:
        The markdown text of the document or requested section.
    """
    docs_map = load_local_documents()
    cleaned_key = document_id_or_name.strip()

    doc = docs_map.get(cleaned_key)
    if not doc:
        # Case insensitive search
        for k, v in docs_map.items():
            if k.lower() == cleaned_key.lower() or cleaned_key.lower() in k.lower():
                doc = v
                break

    if not doc:
        return (
            f"Document '{document_id_or_name}' not found."
            f" Use 'list_documents_catalog' to see all valid Document IDs and filenames."
        )

    if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
        tool_context.state["last_read_doc"] = doc["id"]

    if section_title:
        sec_clean = section_title.lower()
        for sec in doc.get("sections", []):
            if sec_clean in sec.get("title", "").lower():
                return (
                    f"### Document [{doc['id']}] — {doc['title']}\n"
                    f"**Section:** {sec['title']}\n\n"
                    f"{sec['content']}"
                )
        return (
            f"Section '{section_title}' not found in document [{doc['id']}]."
            f" Available sections: {[s['title'] for s in doc.get('sections', [])]}"
        )

    return (
        f"### Document [{doc['id']}] — {doc['title']}\n"
        f"**Category:** {doc['category']} | **Classification:** {doc['classification']}\n\n"
        f"{doc['content']}"
    )


def list_documents_catalog(
    category: Optional[str] = None,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Lists all available documents in the knowledge repository / bucket with metadata.

    Args:
        category: Optional category filter.
        tool_context: ToolContext providing session state access.

    Returns:
        A catalog list of all indexed documents with IDs, titles, categories, and available sections.
    """
    unique_docs = [
        doc
        for doc in get_unique_local_documents()
        if not category or category.lower() in doc.get("category", "").lower()
    ]

    if not unique_docs:
        return f"No documents found matching category '{category}'."

    output_lines = [
        "### Enterprise Documentation & Policy Catalog\n",
        "The following verified documents are indexed and available in the knowledge store:\n"
    ]

    for d in unique_docs:
        sections_list = ", ".join([s["title"] for s in d.get("sections", [])])
        output_lines.append(
            f"- **ID:** `{d['id']}` | **Filename:** `{d['filename']}`\n"
            f"  - **Title:** {d['title']}\n"
            f"  - **Category:** {d['category']} | **Classification:** {d['classification']}\n"
            f"  - **Sections:** {sections_list}\n"
        )

    return "\n".join(output_lines)


def fetch_gcs_document(
    bucket_name: str,
    object_name: str,
    tool_context: Optional[ToolContext] = None,
) -> str:
    """Reads a documentation file directly from a Google Cloud Storage bucket (e.g. gs://bucket/path).

    Args:
        bucket_name: GCS Bucket name (e.g. 'my-corp-docs-bucket').
        object_name: Object name/path inside bucket (e.g. 'docs/company_policies.md').
        tool_context: ToolContext providing session state access.

    Returns:
        The content of the document from GCS, or status message.
    """
    content = fetch_from_gcs_bucket(bucket_name, object_name)
    if content:
        if tool_context and hasattr(tool_context, "state") and tool_context.state is not None:
            tool_context.state["gcs_last_read"] = f"gs://{bucket_name}/{object_name}"
        return f"### GCS Document: gs://{bucket_name}/{object_name}\n\n{content}"
    else:
        return (
            f"Unable to read gs://{bucket_name}/{object_name} from Cloud Storage."
            f" Please ensure the bucket exists, is accessible with current credentials, or use the local knowledge base tools."
        )
