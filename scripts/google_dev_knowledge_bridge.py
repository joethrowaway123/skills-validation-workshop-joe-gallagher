#!/usr/bin/env python3
"""stdio <-> Streamable HTTP bridge for Google's Developer Knowledge MCP server.

Google's hosted MCP endpoint (https://developerknowledge.googleapis.com/mcp)
allows unauthenticated tool *discovery* but requires an ADC bearer token plus a
quota project for tool *calls*. Because gcloud access tokens expire, a static
Authorization header in opencode.json would go stale after about an hour.

OpenCode launches this script as a local MCP server. Every JSON-RPC message on
stdin is forwarded to the remote endpoint with a freshly resolved ADC token and
the response is written back to stdout (MCP stdio uses newline-delimited JSON).

Configuration is via the standard environment:
  GOOGLE_MCP_URL, GOOGLE_CLOUD_QUOTA_PROJECT, GOOGLE_CLOUD_PROJECT
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

import google.auth
from google.auth.transport.requests import Request as GoogleAuthRequest

URL = os.getenv("GOOGLE_MCP_URL", "https://developerknowledge.googleapis.com/mcp")
SCOPES = ["https://www.googleapis.com/auth/cloud-platform"]
DEFAULT_PROJECT = "qwiklabs-gcp-01-071c8570a002"
TIMEOUT = 60

_credentials = None


def auth_headers() -> dict[str, str]:
    """Build fresh ADC auth headers for the Developer Knowledge endpoint."""
    global _credentials
    project = (
        os.getenv("GOOGLE_CLOUD_QUOTA_PROJECT")
        or os.getenv("GOOGLE_CLOUD_PROJECT")
        or DEFAULT_PROJECT
    )
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        if _credentials is None or not _credentials.valid:
            credentials, _ = google.auth.default(scopes=SCOPES)
            if project:
                credentials = credentials.with_quota_project(project)
            if not credentials.valid:
                credentials.refresh(GoogleAuthRequest())
            _credentials = credentials
        headers["Authorization"] = f"Bearer {_credentials.token}"
        if project:
            headers["X-Goog-User-Project"] = project
    except Exception as exc:  # pragma: no cover - surfaced in stderr only
        print(f"[dev-knowledge-bridge] auth error: {exc}", file=sys.stderr, flush=True)
    return headers


def as_json_rpc(body: bytes, message_id) -> str:
    """Return a JSON-RPC string, unwrapping an SSE frame if one is received."""
    text = body.decode("utf-8", errors="replace").strip()
    if text.startswith("event:") or "\ndata:" in text or text.startswith("data:"):
        chunks = [
            line[len("data:") :].strip()
            for line in text.splitlines()
            if line.startswith("data:")
        ]
        if chunks:
            text = chunks[-1]
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        return json.dumps(
            {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {"code": -32000, "message": text[:500] or "Empty MCP response"},
            }
        )


def forward(payload: bytes, message_id) -> str:
    request = urllib.request.Request(
        URL, data=payload, headers=auth_headers(), method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return as_json_rpc(response.read(), message_id)
    except urllib.error.HTTPError as exc:
        return as_json_rpc(exc.read(), message_id)
    except Exception as exc:
        return json.dumps(
            {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {"code": -32000, "message": str(exc)},
            }
        )


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        # Notifications carry no id; the endpoint is stateless, so skip them.
        if "id" not in message:
            continue
        sys.stdout.write(forward(line.encode("utf-8"), message["id"]) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
