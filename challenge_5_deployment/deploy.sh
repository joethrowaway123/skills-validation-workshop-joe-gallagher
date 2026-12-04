#!/usr/bin/env bash
# Deploy Challenge 5 (the standalone workout coach) to Google Cloud Run using ADK.
#
# WARNING: This is a real cloud deployment through Cloud Build/Docker. To start
# the agent locally with the normal ADK Web UI, use ./run_app.sh instead.
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT="${GOOGLE_CLOUD_PROJECT:-qwiklabs-gcp-01-ee1df2eabe3f}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-workout-coach-service}"
APP_NAME="${APP_NAME:-challenge_5_deployment}"
DRY_RUN=0
WITH_UI=0
CONFIRM=0

usage() {
  cat <<'EOF'
Usage: ./challenge_5_deployment/deploy.sh [OPTIONS]

Deploy the standalone workout coach ADK app to Google Cloud Run.

This is NOT a local launcher: it uses Cloud Build/Docker. To run the agent
locally with the ADK Web UI, use ./run_app.sh instead.

Options:
  --confirm              Required to actually deploy (safety guard).
  --dry-run              Print the deployment command without executing it.
  --with-ui              Also deploy the ADK dev UI (API server only by default).
  --project ID           GCP project (default: $GOOGLE_CLOUD_PROJECT or lab project).
  --region REGION        GCP region (default: $GOOGLE_CLOUD_LOCATION or us-central1).
  --service-name NAME    Cloud Run service name (default: workout-coach-service).
  -h, --help             Show this help.

Prerequisites: authenticated gcloud CLI, Cloud Build permissions, and the
Vertex AI API enabled on the project. See the challenge README for details.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --confirm) CONFIRM=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --with-ui) WITH_UI=1 ;;
    --project) PROJECT="${2:?--project requires a value}"; shift ;;
    --region) REGION="${2:?--region requires a value}"; shift ;;
    --service-name) SERVICE_NAME="${2:?--service-name requires a value}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
  shift
done

cmd=(
  adk deploy cloud_run
  --project "$PROJECT"
  --region "$REGION"
  --service_name "$SERVICE_NAME"
  --app_name "$APP_NAME"
)
if [[ "$WITH_UI" -eq 1 ]]; then
  cmd+=(--with_ui)
fi
cmd+=("$APP_DIR")

echo "Deployment command:"
printf '  %q' "${cmd[@]}"
echo
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "Dry run only: deployment was not executed."
  exit 0
fi
if [[ "$CONFIRM" -ne 1 ]]; then
  echo "Refusing to deploy without --confirm (this uses Cloud Build/Docker)." >&2
  echo "To start the agent locally with the ADK Web UI, run: ./challenge_5_deployment/run_app.sh" >&2
  exit 1
fi

exec "${cmd[@]}"
