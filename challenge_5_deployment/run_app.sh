#!/usr/bin/env bash
# Start the standalone Challenge 5 workout coach in the ADK Web UI (local runtime).
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8000}"

export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
export GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-us-central1}"

echo "=========================================================="
echo " Starting ADK Web UI for challenge_5_deployment on port $PORT"
echo " Project: ${GOOGLE_CLOUD_PROJECT:-<unset>}"
echo " Region:  $GOOGLE_CLOUD_LOCATION"
echo "=========================================================="

exec adk web --port "$PORT" --allow_origins "*" "$APP_DIR" "$@"
