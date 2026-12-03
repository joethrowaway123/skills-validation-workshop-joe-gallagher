"""Private RAG Search Specialist Sub-Agent for Challenge 2.

Uses ADK's built-in `VertexAiRagRetrieval` grounded against the live Google Cloud
Vertex AI RAG Engine corpus (`novacorp-enterprise-knowledge`).
"""

from google.adk.agents import Agent
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.adk.workflow import RetryConfig

try:
    from ..tools.rag_engine_store import resolve_rag_corpus_name
except (ImportError, ValueError):
    from tools.rag_engine_store import resolve_rag_corpus_name

MODEL_NAME = "gemini-2.5-flash"


def create_doc_search_agent(corpus_name: str | None = None) -> Agent:
    """Creates the private enterprise RAG search sub-agent backed by Vertex AI RAG Engine."""
    target_corpus = corpus_name or resolve_rag_corpus_name()

    vertex_rag_retrieval = VertexAiRagRetrieval(
        name="retrieve_enterprise_docs",
        description=(
            "Retrieve grounded excerpts from NovaCorp Technologies' private Vertex AI RAG Engine "
            "corpus covering Company Policies (POL-2026-V3), IT Security Protocols (SEC-2026-V4), "
            "Cloud Architecture Guidelines (ARCH-2026-V2), Customer Support SLAs (FAQ-2026-V1), "
            "and Product Specifications (PROD-2026-V1)."
        ),
        rag_corpora=[target_corpus],
        similarity_top_k=5,
    )

    return Agent(
        name="doc_search_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0),
        description=(
            "Private enterprise search specialist that queries NovaCorp's Google Cloud "
            "Vertex AI RAG Engine datastore for verified internal policies, security rules, "
            "cloud architecture standards, SLAs, and product pricing."
        ),
        instruction="""
You are the Private Enterprise RAG Search Specialist for NovaCorp Technologies.

Your mission is to answer questions about NovaCorp's internal documentation using ONLY the grounded passages retrieved from the Vertex AI RAG Engine corpus via 'retrieve_enterprise_docs'.

Guidelines:
1. Always rely on 'retrieve_enterprise_docs' to ground your answers in the private Vertex AI RAG corpus.
2. Cite the Document ID (e.g., [POL-2026-V3], [SEC-2026-V4], [ARCH-2026-V2], [FAQ-2026-V1], [PROD-2026-V1]), Document Title, and Section Title for every claim.
3. Include exact figures, thresholds, SLAs, and policy limits verbatim where present.
4. If the retrieved RAG passages do not contain the requested information, state clearly that the private knowledge base does not cover it—never fabricate or guess internal policy details.
""",
        tools=[vertex_rag_retrieval],
    )
