# Challenge 1: Multi-Agent Workflows, Session State, and HITL

## Overview

This challenge demonstrates how to build a production-grade multi-agent system using Google's **Agent Development Kit (ADK)** (`google-adk`).

### Objectives & Requirements
- **Multi-Agent System**: Specialized sub-agents coordinated by an intelligent Root Agent.
- **Workflow Pipeline**: A deterministic 3-stage workflow that **researches** the user request, **validates** it, and **refines** it into a polished final deliverable.
- **Session State Management**: Shared session state across conversational turns, allowing agents to pass intermediate artifacts (`research_notes`, `validation_report`, `refined_output`).
- **Handoffs & Routing**: Automatic delegation and explicit handoffs between agents (`root_coordinator` -> `greeting_agent`, `research_pipeline`, `feedback_agent`).
- **Bonus (Human-in-the-Loop)**: User feedback collection asking whether the response is adequate and recording human review in session state.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([User Request]) --> RootAgent[Root Coordinator Agent]
    
    subgraph MultiAgentSystem ["ADK Multi-Agent System"]
        RootAgent -->|Greeting / Capabilities| GreetingAgent[Greeting Agent]
        RootAgent -->|Research Inquiries| ResearchPipeline[Research Pipeline Workflow]
        RootAgent -->|Feedback & Ratings| FeedbackAgent[Human-in-the-Loop Feedback Agent]
        
        subgraph SequentialWorkflow ["3-Stage Sequential Workflow"]
            Researcher[1. Research Agent<br/>Tools: search_knowledge_base] -->|writes 'research_notes'| Validator[2. Validation Agent<br/>Fact-check & Coverage Audit]
            Validator -->|writes 'validation_report'| Refiner[3. Refinement Agent<br/>Editorial & Executive Synthesis]
        end
        
        ResearchPipeline --> SequentialWorkflow
    end
    
    subgraph SessionState ["Shared Session State (InMemorySessionService)"]
        StateData["• research_notes<br/>• validation_report<br/>• refined_output<br/>• search_history<br/>• human_feedback"]
    end
    
    Researcher -.->|Write| StateData
    Validator -.->|Read/Write| StateData
    Refiner -.->|Read/Write| StateData
    FeedbackAgent -.->|Read/Write| StateData
    
    Refiner --> Response([Polished Final Deliverable])
    Response --> FeedbackAgent
    FeedbackAgent -->|Confirm Adequacy| User
```

---

## File Structure

```text
challenge-1-workflows/
├── __init__.py
├── README.md               # Detailed architectural and usage guide
├── agent.py                # ADK discovery entrypoint (root_agent)
├── main.py                 # Automated showcase and interactive CLI runner
├── workflow.py             # Sequential workflow (Research -> Validation -> Refinement)
├── test_challenge1.py      # Automated test suite (unit and integration tests)
├── agents/
│   ├── __init__.py
│   ├── root_agent.py       # Root coordinator agent managing routing and handoffs
│   ├── greeting_agent.py   # Specialized agent for hellos, farewells, system info
│   ├── researcher.py       # Researches queries and writes to 'research_notes'
│   ├── validator.py        # Validates research notes and writes to 'validation_report'
│   ├── refiner.py          # Synthesizes notes & validation into 'refined_output'
│   └── feedback_agent.py   # Human-in-the-loop agent confirming response adequacy
└── tools/
    ├── __init__.py
    └── research_tools.py   # search_knowledge_base and record_feedback tools
```

---

## How Requirements Are Fulfilled

| Requirement | Implementation Component | Details |
| :--- | :--- | :--- |
| **Multi-Agent System** | `agents/root_agent.py`, `agents/*.py` | Root coordinator orchestrates specialized sub-agents (`greeting_agent`, `feedback_agent`, and `research_pipeline`). |
| **Request Routing & Handoffs** | `root_coordinator` (`sub_agents=[...]`) | ADK auto-delegation and transfer tools evaluate user intent and route to the specialist. |
| **3-Stage Workflow** | `workflow.py` (`SequentialAgent`) | Executes `research_agent` -> `validation_agent` -> `refinement_agent` in strict sequence. |
| **Session State Data Passing** | `InMemorySessionService`, `output_key` | Sub-agents write to `output_key` (`research_notes`, `validation_report`, `refined_output`), which subsequent agents read directly from `{session_state_var}`. |
| **Bonus: Human Input** | `agents/feedback_agent.py`, `tools/research_tools.py` | Solicits user evaluation, logs adequacy boolean and review comments directly into `session.state['human_feedback']`. |

---

## Running Challenge 1

### 1. Automated Showcase
Runs an end-to-end automated demonstration of routing, 3-stage workflow execution, session state inspection, and human feedback:

```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/main.py
```

### 2. Interactive CLI Mode
Interact with the multi-agent system directly via terminal:

```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/main.py --interactive
```

### 3. Run Automated Tests
Run the automated test suite verifying structure, tools, sequential workflow execution, and state persistence:

```bash
cd ~/skills-validation-workshop-joe-gallagher
python3 challenge_1_workflows/test_challenge1.py
```

---

### 4. Running with the ADK Web GUI (Browser Interface)

The Google Agent Development Kit includes a built-in FastAPI + Web UI server (`adk web`).

#### A. Launching via Helper Script
```bash
cd ~/skills-validation-workshop-joe-gallagher
./run_web.sh
```

#### B. Direct CLI Command
```bash
# Ensure GCP environment variables are set (for Vertex AI)
export GOOGLE_GENAI_USE_VERTEXAI=True
export GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-01-ee1df2eabe3f
export GOOGLE_CLOUD_LOCATION=us-central1

# Start ADK Web UI from workshop root
cd ~/skills-validation-workshop-joe-gallagher
adk web --port 8000 --allow_origins "*" .
```

#### B. Accessing the Web GUI
- **Google Cloud Shell**: Click the **Web Preview** button in the top-right toolbar of Cloud Shell -> select **Preview on port 8000** (or change port to 8000).
- **Local Machine / Direct Browser**: Open [http://127.0.0.1:8000](http://127.0.0.1:8000) or [http://localhost:8000](http://localhost:8000).

#### C. Features Available in the ADK Web UI
1. **Interactive Chat**: Send queries like `"Research quantum computing"` or `"Hi, what can you do?"`.
2. **Session State Inspector**: Real-time panel showing `research_notes`, `validation_report`, `refined_output`, and `human_feedback`.
3. **Multi-Agent Graph & Trace**: Visualizes handoffs from `root_coordinator` down through the sequential pipeline (`research_agent` -> `validation_agent` -> `refinement_agent`).
4. **Events Timeline**: Shows each function call, tool invocation (`search_knowledge_base`), and model response step-by-step.
