#!/usr/bin/env bash
# Deploy the Alaska Department of Snow (ADS) ADK app to Vertex AI Agent Engine
# (prerequisite for registering the agent inside Gemini Enterprise).
#
# Usage:
#   ./challenge_6_dept_of_snow/deploy_agent_engine.sh --dry-run
#   ./challenge_6_dept_of_snow/deploy_agent_engine.sh --confirm
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
REGION="${AGENT_ENGINE_REGION:-us-central1}"
DISPLAY_NAME="${DISPLAY_NAME:-ADS Storm Response Coordinator}"
DESCRIPTION="${DESCRIPTION:-Alaska Department of Snow multi-agent storm-response coordinator for field dispatch, road status, and 511 public alerts.}"
AGENT_ENGINE_ID="${AGENT_ENGINE_ID:-}"
DRY_RUN=0
CONFIRM=0

usage() {
  cat <<'EOF'
Usage: ./challenge_6_dept_of_snow/deploy_agent_engine.sh [OPTIONS]

Deploy the Challenge 6 ADS multi-agent app to Vertex AI Agent Engine.
After deployment, pass the returned reasoningEngine resource name to
./challenge_6_dept_of_snow/register_gemini_enterprise.sh.

Options:
  --dry-run                Print the `adk deploy agent_engine` command without executing it.
  --confirm                Required to execute the cloud deployment.
  --project ID             GCP project ID (default: $GOOGLE_CLOUD_PROJECT or gcloud config).
  --region REGION          GCP region (default: $GOOGLE_CLOUD_LOCATION or us-central1).
  --display-name NAME      Display name in Agent Engine.
  --agent-engine-id ID     Optional existing Agent Engine ID to update in place.
  -h, --help               Show this help.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --confirm) CONFIRM=1 ;;
    --project) PROJECT="${2:?--project requires a value}"; shift ;;
    --region) REGION="${2:?--region requires a value}"; shift ;;
    --display-name) DISPLAY_NAME="${2:?--display-name requires a value}"; shift ;;
    --agent-engine-id) AGENT_ENGINE_ID="${2:?--agent-engine-id requires a value}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
  shift
done

if [[ -z "$PROJECT" ]]; then
  echo "Error: set GOOGLE_CLOUD_PROJECT, configure gcloud, or pass --project." >&2
  exit 1
fi

cmd=(
  adk deploy agent_engine
  --project "$PROJECT"
  --region "$REGION"
  --display_name "$DISPLAY_NAME"
  --description "$DESCRIPTION"
  --agent_engine_config_file "$APP_DIR/.agent_engine_config.json"
)
if [[ -n "$AGENT_ENGINE_ID" ]]; then
  cmd+=(--agent_engine_id "$AGENT_ENGINE_ID")
fi
cmd+=("$APP_DIR")

echo "Agent Engine deployment command:"
printf ' '
printf ' %q' "${cmd[@]}"
echo

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "Dry run only: deployment was not executed."
  exit 0
fi

if [[ "$CONFIRM" -ne 1 ]]; then
  echo "Refusing to deploy without --confirm." >&2
  echo "Test locally first with: ./challenge_6_dept_of_snow/run_app.sh" >&2
  exit 1
fi

export GOOGLE_GENAI_USE_ENTERPRISE=1
exec "${cmd[@]}"
