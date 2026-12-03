"""Tools package for Challenge 2 RAG."""

try:
    from .rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
    )
    from .gcs_utils import (
        load_local_documents,
        fetch_from_gcs_bucket,
        upload_docs_to_gcs_bucket,
        get_docs_directory,
    )
except (ImportError, ValueError):
    from tools.rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
    )
    from tools.gcs_utils import (
        load_local_documents,
        fetch_from_gcs_bucket,
        upload_docs_to_gcs_bucket,
        get_docs_directory,
    )

__all__ = [
    "search_knowledge_base",
    "read_document",
    "list_documents_catalog",
    "fetch_gcs_document",
    "load_local_documents",
    "fetch_from_gcs_bucket",
    "upload_docs_to_gcs_bucket",
    "get_docs_directory",
]
