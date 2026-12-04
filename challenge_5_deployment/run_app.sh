#!/usr/bin/env bash
# Start the Challenge 5 workout coach in the standard ADK Web UI.
# This is a local runtime (no Docker, no Cloud Build, no deployment).
set -e

export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_GENAI_USE_VERTEXAI=True
export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || echo qwiklabs-gcp-01-071c8570a002)}"
export GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-us-central1}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PORT="${PORT:-8000}"

echo "=========================================================="
echo " Starting ADK Web UI for challenge_5_deployment on port $PORT"
echo " Project: $GOOGLE_CLOUD_PROJECT"
echo " Region:  $GOOGLE_CLOUD_LOCATION"
echo " Access via Cloud Shell Web Preview on port $PORT"
echo " (Local ADK runtime only - no Docker/deployment involved.)"
echo "=========================================================="

cd "$REPO_ROOT"
exec adk web --port "$PORT" --allow_origins "*" "$SCRIPT_DIR" "$@"
