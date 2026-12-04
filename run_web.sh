#!/usr/bin/env bash
# Launch a single challenge (or --all) in the standard ADK Web UI.
# Usage:
#   ./run_web.sh 1                        # Challenge 1 only
#   ./run_web.sh challenge_5_deployment   # Challenge 5 only
#   ./run_web.sh 5 --port 8080            # Custom port
#   ./run_web.sh --all                    # All challenges in one dropdown
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8000}"

usage() {
  cat <<'EOF'
Usage: ./run_web.sh <challenge> [adk web options...]

Runs ONE challenge at a time in the ADK Web UI (default port 8000):
  1 | challenge_1_workflows   Coolness Verification Bureau (multi-agent workflow)
  2 | challenge_2_rag         Enterprise RAG + Google Search
  3 | challenge_3_mcp         Custom MCP + Google Developer Knowledge MCP
  4 | challenge_4_evaluation  Cymbal Retail Customer Service + ADK Eval
  5 | challenge_5_deployment  Standalone Workout Coach (deployable app)
  6 | challenge_6_dept_of_snow Department of Snow
  --all                       Load all challenges together

Examples:
  ./run_web.sh 5
  ./run_web.sh challenge_2_rag --port 8080
EOF
}

if [[ $# -lt 1 || "$1" == "-h" || "$1" == "--help" ]]; then
  usage
  exit 0
fi

TARGET="$1"
shift

case "$TARGET" in
  1|challenge_1_workflows)  APP_DIR="$SCRIPT_DIR/challenge_1_workflows" ;;
  2|challenge_2_rag)        APP_DIR="$SCRIPT_DIR/challenge_2_rag" ;;
  3|challenge_3_mcp)        APP_DIR="$SCRIPT_DIR/challenge_3_mcp" ;;
  4|challenge_4_evaluation) APP_DIR="$SCRIPT_DIR/challenge_4_evaluation" ;;
  5|challenge_5_deployment) APP_DIR="$SCRIPT_DIR/challenge_5_deployment" ;;
  6|challenge_6_dept_of_snow) APP_DIR="$SCRIPT_DIR/challenge_6_dept_of_snow" ;;
  --all|all)                APP_DIR="$SCRIPT_DIR" ;;
  *)
    echo "Unknown challenge: $TARGET" >&2
    usage >&2
    exit 1
    ;;
esac

export GOOGLE_GENAI_USE_ENTERPRISE=1
export GOOGLE_CLOUD_PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
export GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-us-central1}"

echo "=========================================================="
echo " Starting ADK Web UI ($(basename "$APP_DIR")) on port $PORT"
echo " Project: ${GOOGLE_CLOUD_PROJECT:-<unset>}"
echo " Region:  $GOOGLE_CLOUD_LOCATION"
echo "=========================================================="

exec adk web --port "$PORT" --allow_origins "*" "$APP_DIR" "$@"
