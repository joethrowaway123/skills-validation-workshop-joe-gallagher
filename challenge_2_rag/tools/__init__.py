"""Tools package for Challenge 2 RAG."""

try:
    from .rag_tools import (
        search_knowledge_base,
        read_document,
        list_documents_catalog,
        fetch_gcs_document,
    )
    from .rag_engine_store import (
        create_rag_data_store,
        query_rag_data_store,
        list_rag_data_stores,
        resolve_rag_corpus_name,
    )
    from .gcs_utils import (
        load_local_documents,
        get_unique_local_documents,
        get_default_bucket_name,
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
    from tools.rag_engine_store import (
        create_rag_data_store,
        query_rag_data_store,
        list_rag_data_stores,
        resolve_rag_corpus_name,
    )
    from tools.gcs_utils import (
        load_local_documents,
        get_unique_local_documents,
        get_default_bucket_name,
        fetch_from_gcs_bucket,
        upload_docs_to_gcs_bucket,
        get_docs_directory,
    )

__all__ = [
    "search_knowledge_base",
    "read_document",
    "list_documents_catalog",
    "fetch_gcs_document",
    "create_rag_data_store",
    "query_rag_data_store",
    "list_rag_data_stores",
    "resolve_rag_corpus_name",
    "load_local_documents",
    "get_unique_local_documents",
    "get_default_bucket_name",
    "fetch_from_gcs_bucket",
    "upload_docs_to_gcs_bucket",
    "get_docs_directory",
]
