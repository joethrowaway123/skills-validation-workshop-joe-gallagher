"""Document storage and GCS synchronization utilities for Challenge 2 RAG."""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Default local documents directory
DEFAULT_DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"
DEFAULT_PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-01-ee1df2eabe3f")
DEFAULT_GCS_BUCKET = os.environ.get("RAG_GCS_BUCKET", f"{DEFAULT_PROJECT_ID}-rag-docs")


def get_default_bucket_name() -> str:
    """Returns the default GCS bucket name for Challenge 2 enterprise documents."""
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT", DEFAULT_PROJECT_ID)
    return os.environ.get("RAG_GCS_BUCKET", f"{project_id}-rag-docs")


def get_docs_directory() -> Path:
    """Returns the resolved local docs directory path."""
    env_dir = os.getenv("RAG_DOCS_DIR")
    if env_dir:
        return Path(env_dir)
    return DEFAULT_DOCS_DIR


def get_unique_local_documents() -> List[Dict[str, Any]]:
    """Returns a deduplicated list of parsed local documents (one entry per document ID)."""
    docs_map = load_local_documents()
    seen_ids = set()
    unique_docs: List[Dict[str, Any]] = []
    for doc in docs_map.values():
        doc_id = doc.get("id")
        if doc_id and doc_id not in seen_ids:
            seen_ids.add(doc_id)
            unique_docs.append(doc)
    return unique_docs


def load_local_documents() -> Dict[str, Dict[str, Any]]:
    """Loads and parses all markdown documents from the docs repository.

    Returns:
        Dict mapping document ID / filename to document details:
        {
            "id": "POL-2026-V3",
            "filename": "company_policies.md",
            "title": "NovaCorp Technologies — Employee Handbook & Company Policies",
            "category": "Human Resources & Operations",
            "classification": "Internal",
            "content": full_text,
            "sections": [{"title": "1. Remote Work", "content": text}],
            "uri": "docs/company_policies.md"
        }
    """
    docs_dir = get_docs_directory()
    documents = {}

    if not docs_dir.exists():
        return documents

    for file_path in docs_dir.glob("*.md"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            parsed = parse_markdown_document(content, file_path.name)
            doc_id = parsed["id"]
            documents[doc_id] = parsed
            # Also index by filename and stem for convenient lookup
            documents[file_path.name] = parsed
            documents[file_path.stem] = parsed
        except Exception as e:
            print(f"Error loading document {file_path}: {e}")

    return documents


def parse_markdown_document(content: str, filename: str) -> Dict[str, Any]:
    """Parses markdown document metadata, title, and hierarchical sections."""
    lines = content.split("\n")
    title = filename.replace(".md", "").replace("_", " ").title()
    doc_id = filename.replace(".md", "").upper()
    category = "General"
    classification = "Internal"

    # Extract title from first # heading
    for line in lines:
        if line.startswith("# "):
            title = line.replace("# ", "").strip()
            break

    # Extract metadata fields if present
    id_match = re.search(r"\*\*Document ID:\*\*\s*`?([A-Za-z0-9_-]+)`?", content)
    if id_match:
        doc_id = id_match.group(1)

    cat_match = re.search(r"\*\*Category:\*\*\s*([^\n]+)", content)
    if cat_match:
        category = cat_match.group(1).strip()

    class_match = re.search(r"\*\*Classification:\*\*\s*([^\n]+)", content)
    if class_match:
        classification = class_match.group(1).strip()

    # Parse sections based on ## and ### headings
    sections = []
    current_section_title = "Overview"
    current_section_lines = []

    for line in lines:
        if line.startswith("## ") or line.startswith("### "):
            if current_section_lines:
                sections.append({
                    "title": current_section_title,
                    "content": "\n".join(current_section_lines).strip()
                })
                current_section_lines = []
            current_section_title = re.sub(r"^#{2,3}\s*", "", line).strip()
        else:
            current_section_lines.append(line)

    if current_section_lines:
        sections.append({
            "title": current_section_title,
            "content": "\n".join(current_section_lines).strip()
        })

    return {
        "id": doc_id,
        "filename": filename,
        "title": title,
        "category": category,
        "classification": classification,
        "content": content,
        "sections": sections,
        "uri": f"docs/{filename}"
    }


def fetch_from_gcs_bucket(bucket_name: str, object_name: str) -> Optional[str]:
    """Attempts to fetch a document from a Google Cloud Storage bucket.

    Args:
        bucket_name: Name of the GCS bucket.
        object_name: Object path inside the bucket (e.g. 'docs/company_policies.md').

    Returns:
        Document text content, or None if bucket/object is unavailable.
    """
    try:
        from google.cloud import storage

        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(object_name)
        if blob.exists():
            return blob.download_as_text()
        logger.warning("GCS object gs://%s/%s does not exist.", bucket_name, object_name)
    except Exception as exc:
        logger.warning("Failed to fetch gs://%s/%s: %s", bucket_name, object_name, exc)
        return None
    return None


def upload_docs_to_gcs_bucket(bucket_name: str, prefix: str = "docs/") -> Dict[str, str]:
    """Uploads local synthetic documents to a GCS bucket.

    Args:
        bucket_name: Destination GCS bucket name.
        prefix: Object prefix / folder inside bucket.

    Returns:
        Dict mapping filename to gs:// URI.
    """
    results = {}
    docs_dir = get_docs_directory()
    try:
        from google.cloud import storage
        client = storage.Client()
        bucket = client.bucket(bucket_name)

        for file_path in docs_dir.glob("*.md"):
            blob_name = f"{prefix}{file_path.name}"
            blob = bucket.blob(blob_name)
            blob.upload_from_filename(str(file_path), content_type="text/markdown")
            results[file_path.name] = f"gs://{bucket_name}/{blob_name}"
    except Exception as e:
        results["error"] = str(e)
    return results
