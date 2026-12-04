# Challenge 5 — Deployable Workout Coach Agent

This lab is a **standalone ADK app** generated with the official boilerplate command
`adk create challenge_5_deployment` and customized into a simple workout coaching
agent. It does not import from, or depend on, challenges 1–4 — you can copy this one
folder anywhere and run or deploy it on its own.

| Requirement | Implementation |
| :--- | :--- |
| ADK-generated boilerplate app | `agent.py`, `__init__.py`, `.env` (from `adk create`) |
| Standalone app (no other challenges) | imports only `google.adk` / `google.genai` |
| Workout coaching agent | [`agent.py`](./agent.py) — `create_workout_coach_agent()` |
| ADK Web / CLI discovery | `root_agent` and `agent` exported from `agent.py` |
| **Local UI runtime (start here)** | [`run_app.sh`](./run_app.sh) — same `adk web` UI as the other challenges, no Docker |
| Deployment to Google Cloud Run (optional) | [`deploy.sh`](./deploy.sh) using `adk deploy cloud_run`, [`requirements.txt`](./requirements.txt) |
| Demo CLI + interactive chat | [`main.py`](./main.py) |
| Offline test suite | [`test_challenge5.py`](./test_challenge5.py) |

> Folder naming: `challenge_5_deployment` uses underscores because ADK 2.13 only
> accepts valid Python identifiers as app names for `POST /run_sse` in `adk web`.

---

## 1. The Agent

`workout_coach_agent` runs on `gemini-2.5-flash` (Vertex AI) with
`RetryConfig(max_attempts=4, initial_delay=2.0, backoff_factor=2.0)`. It:

1. Asks for goal, experience, days/week, session length, equipment, and injuries.
2. Produces a weekly split with warm-up, sets × reps, rest, cool-down, and a
   progression rule.
3. Offers bodyweight alternatives and scales the plan to experience level.
4. Refuses to diagnose or treat injuries and recommends a clinician when needed.
5. Ends with one focused follow-up question to refine the plan.

The full system instruction is in `WORKOUT_COACH_INSTRUCTION` in `agent.py`.

---

## 2. Run Locally (from the repository root)

**To start the app with the normal ADK Web UI, use `run_app.sh`:**

```bash
./challenge_5_deployment/run_app.sh
```

This launches the standard local `adk web` runtime on port 8000 (override with
`PORT=8123 ./challenge_5_deployment/run_app.sh`) and opens only the workout coach.
It is the same UI you get from `./run_web.sh` — no Docker, no Cloud Build, no deployment.
If you prefer the repo-wide launcher, run `./run_web.sh` and select
`challenge_5_deployment` from the dropdown.

Other local options:

```bash
# ADK terminal chat (no browser)
adk run challenge_5_deployment

# Inspect the agent instruction (no LLM call)
python3 challenge_5_deployment/main.py --show-instruction

# Automated showcase (live Gemini on Vertex AI)
python3 challenge_5_deployment/main.py

# Interactive chat
python3 challenge_5_deployment/main.py --interactive

# Offline tests (no LLM calls)
python3 challenge_5_deployment/test_challenge5.py
```

Environment defaults for the CLI above:
`GOOGLE_GENAI_USE_VERTEXAI=True`,
`GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-01-ee1df2eabe3f`,
`GOOGLE_CLOUD_LOCATION=us-central1`. `run_app.sh` exports these for you.

---

## 3. Deploy to Cloud Run (optional — not needed to run the app)

> [!IMPORTANT]
> This is a real cloud deployment and uses Cloud Build/Docker. **It is not how you
> start the app locally** — use `./challenge_5_deployment/run_app.sh` for the ADK
> Web UI. `deploy.sh` also requires an explicit `--confirm` flag.

Prerequisites: authenticated `gcloud` CLI, the Vertex AI API enabled on the project,
and Cloud Build permissions for the default compute service account:

```bash
gcloud auth login
gcloud services enable cloudbuild.googleapis.com run.googleapis.com aiplatform.googleapis.com
gcloud projects add-iam-policy-binding "$GOOGLE_CLOUD_PROJECT" \
  --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/cloudbuild.builds.builder"
```

Preview the exact ADK command without deploying:

```bash
./challenge_5_deployment/deploy.sh --dry-run
```

Deploy (API server only by default; add `--with-ui` to include the ADK dev UI):

```bash
./challenge_5_deployment/deploy.sh --confirm --project qwiklabs-gcp-01-ee1df2eabe3f --region us-central1
# or with the dev UI:
./challenge_5_deployment/deploy.sh --confirm --with-ui
```

The script wraps the ADK-recommended command:

```bash
adk deploy cloud_run \
  --project=qwiklabs-gcp-01-ee1df2eabe3f \
  --region=us-central1 \
  --service_name=workout-coach-service \
  --app_name=challenge_5_deployment \
  /path/to/challenge_5_deployment
```

ADK packages the agent code and `requirements.txt`, builds a container with Cloud
Build, and deploys it to Cloud Run. The deployed service exposes the ADK API
endpoints (`/run_sse`, `/apps`, `/sessions`, …). Without a managed session URI,
sessions are in-memory and are lost when the instance is recycled; add
`--session_service_uri` / `--artifact_service_uri` (e.g. `agentengine://…` or
`gs://…`) in `deploy.sh` for stateful deployments.

---

## 4. Regenerating the Boilerplate

The app was originally scaffolded with:

```bash
adk create challenge_5_deployment \
  --model gemini-2.5-flash \
  --project qwiklabs-gcp-01-ee1df2eabe3f \
  --region us-central1 \
  --type code
```

That generates `agent.py`, `__init__.py`, `.env`, and `.gitignore`. This lab keeps
those files and adds the workout-coach instruction, retry config, discovery
aliases, demo CLI, deployment helper, requirements, and tests.
