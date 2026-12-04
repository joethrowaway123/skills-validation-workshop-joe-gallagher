# Challenge 1 — The Coolness Verification Bureau

Multi-agent Google ADK application demonstrating **root routing/handoffs**, a **3-stage `SequentialAgent` workflow**, **shared session state**, and **human-in-the-loop (HITL) feedback**.

## Key Notes

- **Deterministic 3-stage pipeline:** `SequentialAgent` passes state across `research_agent` → `validation_agent` → `refinement_agent` via `output_key` (`research_notes` → `validation_report` → `refined_output`) and `{key}` / `{refined_output?}` templates.
- **Session state & HITL:** Custom ADK tools (`look_up_slang`, `record_feedback`) persist `slang_word`, `search_history`, and `human_feedback` via `ToolContext.state`.

## Architecture

```mermaid
flowchart TD
    User([User]) --> Root[root_coordinator]
    Root -->|Greetings| Greeting[greeting_agent]
    Root -->|Slang check| Pipeline[research_pipeline / SequentialAgent]
    Root -->|Verdict feedback| Feedback[feedback_agent]

    subgraph Pipeline [3-Stage Sequential Workflow]
        R[1. research_agent<br/>tool: look_up_slang] -->|research_notes| V[2. validation_agent]
        V -->|validation_report| F[3. refinement_agent]
    end

    F -->|refined_output| Feedback
```

## Screenshots

- [`screenshots/updated1.png`](./screenshots/updated1.png) — ADK Web UI showing `root_coordinator` → `greeting_agent` handoff and `research_pipeline` (`look_up_slang` + state updates).
- [`screenshots/updated2.png`](./screenshots/updated2.png) — ADK Web UI showing the `SequentialAgent` graph, `validation_report` / `refined_output` state keys, and handoff to `feedback_agent`.

## Run & Test

```bash
# ADK Web UI (this challenge only)
./run_web.sh 1

# CLI showcase / interactive chat
python3 challenge_1_workflows/main.py
python3 challenge_1_workflows/main.py --interactive

# Offline unit tests (no LLM calls)
python3 challenge_1_workflows/test_challenge1.py
```

**Sample prompts:** *"What is this place and what can you do?"* → *"Vibe check: is 'skibidi' cool?"* → *"Yes, that verdict is adequate."*
