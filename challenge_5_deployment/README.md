# Challenge 5 — Deployable Workout Coach (`Coach Nova`)

Self-contained Google ADK app scaffolded with `adk create` and deployed to **Google Cloud Vertex AI Agent Engine (Agent Runtime)** and **Gemini Enterprise**.

## Key Notes

- **Standalone ADK app (`agent.py`):** `workout_coach_agent` on `gemini-2.5-flash` with `RetryConfig`; gathers goal, experience level, schedule, equipment, and injury constraints to build safe, progressive weekly training plans.
- **Cloud deployment verified:** Deployed to Vertex AI Agent Runtime (`us-central1`, telemetry enabled) and registered in Gemini Enterprise (`coach-nova-app`). Also includes `deploy.sh` for optional Cloud Run deployment (`adk deploy cloud_run`).

## Screenshots

- [`screenshots/quick agent test.png`](./screenshots/quick%20agent%20test.png) — Local ADK agent test.
- [`screenshots/in playground.png`](./screenshots/in%20playground.png) — Vertex AI Playground verification.
- [`screenshots/deployed on platform.png`](./screenshots/deployed%20on%20platform.png) — Deployed `Coach Nova (Workout Coach)` on Google Cloud Agent Runtime (`us-central1`).
- [`screenshots/deployed on enterprise.png`](./screenshots/deployed%20on%20enterprise.png) — Registered in Gemini Enterprise.
- [`screenshots/enterprise works.png`](./screenshots/enterprise%20works.png) — Live Coach Nova conversation inside Gemini Enterprise.

## Run, Test & Deploy

```bash
# Local ADK Web UI
./run_web.sh 5
# or: ./challenge_5_deployment/run_app.sh

# CLI demo & offline tests
python3 challenge_5_deployment/main.py --interactive
python3 challenge_5_deployment/test_challenge5.py

# Optional Cloud Run deployment
./challenge_5_deployment/deploy.sh --dry-run
./challenge_5_deployment/deploy.sh --confirm --with-ui
```
