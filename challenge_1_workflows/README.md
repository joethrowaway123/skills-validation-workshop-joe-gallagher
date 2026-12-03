# Challenge 1: The Coolness Verification Bureau

## Overview

**Theme (easy to demo):** a user proposes a "new cool kid" word, and a bureaucracy of
specialist ADK agents decides whether it is cool. Funny on the surface, serious
underneath: every requirement is exercised in a four-turn demo you can run in one command.

This challenge demonstrates a production-grade multi-agent system built with Google's
**Agent Development Kit (`google-adk`)**. No LangChain, no CrewAI, no raw LLM wrappers.

### Objectives & Requirements

- **Multi-Agent System**: specialized sub-agents coordinated by a Root Agent ("Chief Vibe Officer").
- **Routing & Handoffs**: the root decides where each request goes and ADK performs the transfer.
- **3-Stage Workflow**: a deterministic `SequentialAgent` pipeline that **researches**
  the proposed word, **validates** it, and **refines** it into an official verdict.
- **Session State**: intermediate artifacts (`research_notes`, `validation_report`,
  `refined_output`) are passed between agents and persist across the conversation.
- **Bonus (Human-in-the-Loop)**: a referee asks the user whether the verdict is adequate
  and records the answer into session state.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([User proposes a slang word]) --> RootAgent[Chief Vibe Officer / Root Coordinator]

    subgraph MultiAgentSystem ["ADK Multi-Agent System"]
        RootAgent -->|Greetings / Capabilities| GreetingAgent[Front Desk Hype Coordinator]
        RootAgent -->|"Is X cool?"| Pipeline[Vibe Check Workflow]
        RootAgent -->|Adequacy judgment| FeedbackAgent[Vibe Check Referee]

        subgraph SequentialWorkflow ["3-Stage Sequential Workflow"]
            Researcher[1. Slang Field Researcher<br/>tool: look_up_slang] -->|writes 'research_notes'| Validator[2. Cringe Auditor<br/>score + verdict label]
            Validator -->|writes 'validation_report'| Refiner[3. Verdict Scribe<br/>official Cool-O-Meter verdict]
        end

        Pipeline --> SequentialWorkflow
    end

    subgraph SessionState ["Shared Session State (InMemorySessionService)"]
        Data["• slang_word<br/>• search_history<br/>• research_notes<br/>• validation_report<br/>• refined_output<br/>• human_feedback"]
    end

    Researcher -.->|Write| Data
    Validator -.->|Read/Write| Data
    Refiner -.->|Read/Write| Data
    FeedbackAgent -.->|Write| Data

    Refiner --> Verdict([Official Coolness Verdict])
    Verdict --> FeedbackAgent
    FeedbackAgent -->|"Was it adequate?"| User
```

---

## File Structure

```text
challenge_1_workflows/
├── __init__.py              # Package + ADK discovery exports
├── README.md                # This guide
├── agent.py                 # ADK discovery entrypoint (root_agent / agent)
├── main.py                  # 4-turn automated showcase + interactive CLI
├── workflow.py              # SequentialAgent: Research -> Validation -> Refinement
├── test_challenge1.py       # Automated test suite (no API calls needed)
├── agents/
│   ├── __init__.py
│   ├── root_agent.py        # Chief Vibe Officer: routing + handoffs
│   ├── greeting_agent.py    # Front Desk Hype Coordinator
│   ├── researcher.py        # Slang Field Researcher -> research_notes
│   ├── validator.py         # Cringe Auditor -> validation_report
│   ├── refiner.py           # Verdict Scribe -> refined_output
│   └── feedback_agent.py    # Vibe Check Referee (human-in-the-loop)
└── tools/
    ├── __init__.py
    ├── slang_tools.py       # look_up_slang + record_feedback (ToolContext state)
    └── research_tools.py    # Backwards-compatible re-exports
```

---

## How Requirements Are Fulfilled

| Requirement | Implementation | Details |
| :--- | :--- | :--- |
| **Multi-agent system that responds to a request and generates suitable output** | `agents/root_agent.py` + `agents/*.py` | Root routes to a greeting specialist, the workflow, or the referee; the workflow emits a formatted official verdict. |
| **Routing & handoffs** | `root_coordinator.sub_agents` | ADK auto-delegation plus explicit `transfer_to_agent`. The CLI prints every handoff live. |
| **Workflow: research → validate → refine** | `workflow.py` (`SequentialAgent`) | Strict execution order: `research_agent` → `validation_agent` → `refinement_agent`. |
| **Pass data between agents using session state** | `output_key` + `{key}` instruction injection | Stage 1 writes `research_notes`; stage 2 reads `{research_notes}` and writes `validation_report`; stage 3 reads both and writes `refined_output`. Tools write `slang_word`, `search_history`, and `human_feedback` via `ToolContext.state`. |
| **Bonus: human input on adequacy** | `agents/feedback_agent.py`, `tools/slang_tools.py::record_feedback` | The referee asks "Was that verdict adequate?" and saves the human's answer to `session.state['human_feedback']`. Uses ADK's optional `{refined_output?}` placeholder so it is safe even before a verdict exists. |

> All LLM sub-agents include `RetryConfig(max_attempts=4, initial_delay=2.0,
> backoff_factor=2.0)` from `google.adk.workflow` to survive rate spikes during the
> three-stage pipeline.

---

## Running the Demo

### 1. Automated showcase (recommended — demonstrates everything)

```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/main.py
```

Four clearly labelled turns:

1. **Routing** — `"Yo! What is this place and what can you do?"` → greeting agent.
2. **Workflow + handoffs** — `"Vibe check: is 'skibidi' cool?"` → research → validate → refine.
3. **Session state inspection** — prints every shared-state key and a preview of its value.
4. **Human-in-the-loop** — `"Yeah, that verdict is adequate..."` → referee calls `record_feedback`.

### 2. Interactive CLI

```bash
python3 challenge_1_workflows/main.py --interactive
```

Try: `Is 'rizz' cool?`, then `Is 'sigma' cool?` (watch session state grow across turns),
then `Yes, that verdict was adequate.`

### 3. Automated tests (offline, no API calls)

```bash
python3 challenge_1_workflows/test_challenge1.py
```

### 4. ADK Web GUI

```bash
./run_web.sh
# or: adk web --port 8000 --allow_origins "*" .
```

Select `challenge_1_workflows` from the agent dropdown. The UI shows the handoff graph,
the three-stage trace, and the live session state inspector.

---

## Example Output (shape)

```text
🏆 OFFICIAL COOLNESS VERDICT: skibidi
Cool-O-Meter: 34/100 [███░░░░░░░] CRINGE
The One-Liner: It had its moment; that moment has left the group chat.
Why It's Cool: Universally recognized, which is almost a form of achievement.
Why It Might Make You Cringe: Saying it aloud requires a lawyer.
Bureau Recommendation: Retire immediately, but keep it for the group chat.
Vibe Check: Ask the human whether this verdict is adequate.
```

*(Exact text is generated by Gemini, so the numbers and jokes vary per run.)*
