# Challenge 5 — Deployable Workout Coach (`Coach Nova`)

A **fully self-contained ADK app** scaffolded with `adk create challenge_5_deployment` and customized into a simple workout-planning coach. It has zero dependencies on challenges 1–4 and can be copied anywhere to run locally or deploy to Cloud Run.

## What the Agent Does

`workout_coach_agent` (`gemini-2.5-flash` + `RetryConfig`):
- Gathers goal, experience level, weekly schedule, equipment, and injury constraints.
- Builds a scannable weekly split with warm-ups, sets × reps, rest periods, cool-downs, and progression rules.
- Offers bodyweight alternatives and defers medical/injury issues to a qualified clinician.

## Key Files

- `agent.py` / `__init__.py` — ADK entry point (`root_agent`, `agent`, `create_workout_coach_agent`)
- `run_app.sh` — standalone local ADK Web UI launcher (no Docker)
- `main.py` — CLI showcase, `--interactive` chat, and `--show-instruction`
- `test_challenge5.py` — offline unit + stub-LLM Runner tests
- `deploy.sh` & `requirements.txt` — optional Cloud Run deployment (`adk deploy cloud_run`)

## Run Standalone (Local ADK Web UI)

```bash
# From repo root (either command runs ONLY this app on port 8000):
./run_web.sh 5
./challenge_5_deployment/run_app.sh

# Or directly via ADK CLI:
adk web --port 8000 --allow_origins "*" challenge_5_deployment
adk run challenge_5_deployment
```

### CLI & Offline Tests

```bash
python3 challenge_5_deployment/main.py --show-instruction
python3 challenge_5_deployment/main.py --interactive
python3 challenge_5_deployment/test_challenge5.py
```

## Optional: Deploy to Cloud Run

Uses Cloud Build/Docker to host the ADK API server (add `--with-ui` to include the dev UI):

```bash
./challenge_5_deployment/deploy.sh --dry-run
./challenge_5_deployment/deploy.sh --confirm --with-ui
```
