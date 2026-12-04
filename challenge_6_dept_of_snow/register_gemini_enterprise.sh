#!/usr/bin/env bash
# Register a deployed ADS Agent Engine instance into a Gemini Enterprise app
# via the Discovery Engine v1alpha REST API.
#
# Usage:
#   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --list-engines
#   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --dry-run \
#       --app-id <ENGINE_ID> \
#       --reasoning-engine projects/<PROJECT>/locations/us-central1/reasoningEngines/<ID>
#   ./challenge_6_dept_of_snow/register_gemini_enterprise.sh --confirm \
#       --app-id <ENGINE_ID> \
#       --reasoning-engine projects/<PROJECT>/locations/us-central1/reasoningEngines/<ID>
set -euo pipefail

PROJECT="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}"
LOCATION="${GEMINI_ENTERPRISE_LOCATION:-global}"
APP_ID="${GEMINI_ENTERPRISE_APP_ID:-}"
REASONING_ENGINE="${REASONING_ENGINE:-}"
DISPLAY_NAME="${DISPLAY_NAME:-ADS Storm Response Assistant}"
DESCRIPTION="${DESCRIPTION:-Alaska Department of Snow multi-agent assistant for plow dispatch, road closures, OSRM detour routing, 511 public alerts, and ADS policy grounding.}"
LIST_ENGINES=0
LIST_AGENTS=0
DRY_RUN=0
CONFIRM=0

usage() {
  cat <<'EOF'
Usage: ./challenge_6_dept_of_snow/register_gemini_enterprise.sh [OPTIONS]

Register an Agent Engine-hosted ADS ADK agent with a Gemini Enterprise app.

Options:
  --list-engines           List Gemini Enterprise apps (engines) in the project.
  --list-agents            List agents already registered on --app-id.
  --app-id ID              Target Gemini Enterprise app (engine) ID.
  --reasoning-engine URI   Full Agent Engine resource URI:
                           projects/<PROJECT>/locations/<REGION>/reasoningEngines/<ID>
  --project ID             GCP project ID (default: $GOOGLE_CLOUD_PROJECT or gcloud config).
  --location LOC           Gemini Enterprise multi-region: global (default), us, or eu.
  --display-name NAME      Display name shown in Gemini Enterprise.
  --description TEXT       Description shown in Gemini Enterprise.
  --dry-run                Print the Discovery Engine REST request without executing it.
  --confirm                Required to execute the registration POST call.
  -h, --help               Show this help.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --list-engines) LIST_ENGINES=1 ;;
    --list-agents) LIST_AGENTS=1 ;;
    --app-id) APP_ID="${2:?--app-id requires a value}"; shift ;;
    --reasoning-engine) REASONING_ENGINE="${2:?--reasoning-engine requires a value}"; shift ;;
    --project) PROJECT="${2:?--project requires a value}"; shift ;;
    --location) LOCATION="${2:?--location requires a value}"; shift ;;
    --display-name) DISPLAY_NAME="${2:?--display-name requires a value}"; shift ;;
    --description) DESCRIPTION="${2:?--description requires a value}"; shift ;;
    --dry-run) DRY_RUN=1 ;;
    --confirm) CONFIRM=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
  shift
done

if [[ -z "$PROJECT" ]]; then
  echo "Error: set GOOGLE_CLOUD_PROJECT, configure gcloud, or pass --project." >&2
  exit 1
fi

case "$LOCATION" in
  global) ENDPOINT_HOST="discoveryengine.googleapis.com" ;;
  us|eu)  ENDPOINT_HOST="${LOCATION}-discoveryengine.googleapis.com" ;;
  *) echo "Error: --location must be global, us, or eu." >&2; exit 1 ;;
esac

BASE_URL="https://${ENDPOINT_HOST}/v1alpha/projects/${PROJECT}/locations/${LOCATION}/collections/default_collection"

if [[ "$LIST_ENGINES" -eq 1 ]]; then
  TOKEN="$(gcloud auth print-access-token)"
  curl -sS -H "Authorization: Bearer ${TOKEN}" \
    -H "X-Goog-User-Project: ${PROJECT}" \
    "${BASE_URL}/engines"
  echo
  exit 0
fi

if [[ -z "$APP_ID" ]]; then
  echo "Error: --app-id is required (run with --list-engines to discover available apps)." >&2
  exit 1
fi

AGENTS_URL="${BASE_URL}/engines/${APP_ID}/assistants/default_assistant/agents"

if [[ "$LIST_AGENTS" -eq 1 ]]; then
  TOKEN="$(gcloud auth print-access-token)"
  curl -sS -H "Authorization: Bearer ${TOKEN}" \
    -H "X-Goog-User-Project: ${PROJECT}" \
    "${AGENTS_URL}"
  echo
  exit 0
fi

if [[ -z "$REASONING_ENGINE" ]]; then
  echo "Error: --reasoning-engine is required (e.g., projects/${PROJECT}/locations/us-central1/reasoningEngines/<ID>)." >&2
  exit 1
fi

PAYLOAD="$(python3 - "$DISPLAY_NAME" "$DESCRIPTION" "$REASONING_ENGINE" <<'PY'
import json, sys
print(json.dumps({
    "displayName": sys.argv[1],
    "description": sys.argv[2],
    "adkAgentDefinition": {
        "provisionedReasoningEngine": {
            "reasoningEngine": sys.argv[3],
        }
    },
}, indent=2))
PY
)"

echo "Target Gemini Enterprise endpoint:"
echo "  POST ${AGENTS_URL}"
echo "Payload:"
echo "${PAYLOAD}"

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "Dry run only: registration was not executed."
  exit 0
fi

if [[ "$CONFIRM" -ne 1 ]]; then
  echo "Refusing to register without --confirm." >&2
  exit 1
fi

TOKEN="$(gcloud auth print-access-token)"
curl -sS -X POST \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -H "X-Goog-User-Project: ${PROJECT}" \
  "${AGENTS_URL}" \
  -d "${PAYLOAD}"
echo
