# Challenge 1 — The Coolness Verification Bureau

A multi-agent Google ADK app that judges whether a proposed slang word is cool. Demonstrates **root routing/handoffs**, a **3-stage `SequentialAgent` workflow**, **shared session state**, and **human-in-the-loop (HITL) feedback**.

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

State flows between stages via `output_key` (`research_notes` → `validation_report` → `refined_output`) and `{key}` / `{refined_output?}` instruction templating, while tools (`look_up_slang`, `record_feedback`) persist `slang_word`, `search_history`, and `human_feedback` via `ToolContext.state`.

## Key Files

- `agent.py` / `__init__.py` — ADK discovery entry point (`root_agent`)
- `workflow.py` — 3-stage `SequentialAgent` (`research_agent` → `validation_agent` → `refinement_agent`)
- `agents/` — `root_agent.py`, `greeting_agent.py`, `researcher.py`, `validator.py`, `refiner.py`, `feedback_agent.py`
- `tools/slang_tools.py` — `look_up_slang` and `record_feedback`
- `main.py` — 4-turn showcase & interactive CLI
- `test_challenge1.py` — offline unit tests

## Run Standalone

```bash
# ADK Web UI (this challenge only)
./run_web.sh 1

# CLI showcase / interactive chat
python3 challenge_1_workflows/main.py
python3 challenge_1_workflows/main.py --interactive

# Offline tests (no LLM calls)
python3 challenge_1_workflows/test_challenge1.py
```

### Sample Demo Prompts
- *"What is this place and what can you do?"* (routes to `greeting_agent`)
- *"Vibe check: is 'skibidi' cool?"* (runs Research → Validate → Refine)
- *"Yes, that verdict is adequate."* (records HITL feedback into session state)
