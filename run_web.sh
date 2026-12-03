#!/usr/bin/env bash
# Runner script for ADK Web GUI in Google Cloud Shell
set -e

export GOOGLE_GENAI_USE_VERTEXAI=True
export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-qwiklabs-gcp-01-ee1df2eabe3f}"
export GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-us-central1}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================================="
echo " Starting ADK Web UI on Port 8000"
echo " Project: $GOOGLE_CLOUD_PROJECT"
echo " Region:  $GOOGLE_CLOUD_LOCATION"
echo " Access via Cloud Shell Web Preview on port 8000"
echo "=========================================================="

exec adk web --port 8000 --allow_origins "*" "$@"
