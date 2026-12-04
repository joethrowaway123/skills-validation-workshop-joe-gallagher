#!/usr/bin/env bash
# Launch Challenge 6 (Alaska Department of Snow) in the local ADK Web UI for testing.
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8000}"

export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
export GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-global}"
export ADS_RAG_LOCATION="${ADS_RAG_LOCATION:-us-central1}"

echo "=========================================================="
echo " Starting ADK Web UI: Alaska Department of Snow (ADS)"
echo " Port:    $PORT"
echo " Project: ${GOOGLE_CLOUD_PROJECT:-<unset>}"
echo " Region:  $GOOGLE_CLOUD_LOCATION"
echo "=========================================================="

exec adk web --port "$PORT" --allow_origins "*" "$APP_DIR" "$@"
