"""Sub-agent that uses an EXISTING MCP server provided by Google.

Google hosts the official *Developer Knowledge* MCP server at
``https://developerknowledge.googleapis.com/mcp``. It gives an agent grounded
access to Google's public developer documentation (ADK, Android, Apigee, Cloud
Run, GCS, and more) through three tools: ``answer_query``, ``search_documents``
and ``get_documents``.

We connect with ADK's ``McpToolset`` over Streamable HTTP. No extra API key is
needed for this endpoint in the workshop environment.
"""

from __future__ import annotations

import os

import google.auth
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams
from google.adk.workflow import RetryConfig

MODEL_NAME = "gemini-2.5-flash"
GOOGLE_MCP_URL = os.getenv(
    "GOOGLE_MCP_URL", "https://developerknowledge.googleapis.com/mcp"
)
GOOGLE_MCP_TOOLS = ["answer_query", "search_documents", "get_documents"]
_ADC_SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]
_adc_credentials = None


def adc_auth_headers() -> dict[str, str]:
    """Builds ADC headers for Google's hosted MCP endpoint.

    Tool *discovery* works unauthenticated, but `tools/call` needs a Google
    auth token AND a quota project (user ADC otherwise gets 403). The same
    application-default credentials that power Vertex AI are used here.
    """
    global _adc_credentials
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    project = os.getenv(
        "GOOGLE_CLOUD_QUOTA_PROJECT",
        os.getenv("GOOGLE_CLOUD_PROJECT", ""),
    )
    try:
        if _adc_credentials is None or not _adc_credentials.valid:
            creds, _ = google.auth.default(scopes=_ADC_SCOPES)
            if project:
                creds = creds.with_quota_project(project)
            if not creds.valid:
                creds.refresh(GoogleAuthRequest())
            _adc_credentials = creds
        headers["Authorization"] = f"Bearer {_adc_credentials.token}"
        if project:
            headers["X-Goog-User-Project"] = project
    except Exception:
        # Let the endpoint return its own error if credentials are unavailable.
        pass
    return headers


def create_google_knowledge_toolset() -> McpToolset:
    """Builds the toolset for Google's existing Developer Knowledge MCP server."""
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=GOOGLE_MCP_URL,
            headers=adc_auth_headers(),
            timeout=20,
            sse_read_timeout=60,
        ),
        # Expose only the three first-party documentation tools.
        tool_filter=list(GOOGLE_MCP_TOOLS),
    )


def create_google_knowledge_agent() -> Agent:
    """Creates the sub-agent backed by Google's official MCP server."""
    return Agent(
        name="google_knowledge_agent",
        model=MODEL_NAME,
        retry_config=RetryConfig(
            max_attempts=4, initial_delay=2.0, backoff_factor=2.0
        ),
        description=(
            "Google documentation specialist powered by Google's existing "
            "Developer Knowledge MCP server. Answers questions about Google "
            "developer products, APIs, CLIs and code samples with grounded docs."
        ),
        instruction="""
You are the Google Developer Knowledge specialist for Challenge 3.

Your tools come from an EXISTING MCP server provided by Google -- the official
Developer Knowledge MCP server. Use them for questions about Google developer
products and documentation (ADK, Vertex AI, Cloud Run, Cloud Storage, Android,
Apigee, Gemini APIs, CLI flags, error messages, and code samples):

- answer_query: grounded, synthesized answers to high-level documentation questions.
- search_documents: find relevant official documentation pages and snippets.
- get_documents: retrieve full Markdown content of specific documents.

Rules:
1. ALWAYS ground your answer in the MCP tools. Never rely on unverified model
   memory for API names, flags or code samples.
2. For exact code samples, CLI flags or specific errors, use search_documents /
   get_documents; for conceptual questions prefer answer_query.
3. Cite the documentation sources the MCP tools return and keep answers concise.
4. For arithmetic and unit conversions, hand the request to the custom MCP specialist.
5. If the MCP server is unreachable, say so plainly instead of inventing an answer.
6. If the same request also has an arithmetic/conversion subtask, summarize your
   documentation findings and then transfer to 'custom_mcp_agent' so it can use
   the custom MCP calculator to finish that part.
""",
        tools=[create_google_knowledge_toolset()],
    )
