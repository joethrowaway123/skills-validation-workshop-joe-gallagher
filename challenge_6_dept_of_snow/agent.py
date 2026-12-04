"""Challenge 6: Alaska Department of Snow (ADS) — ADK multi-agent entry point.

Defines the root routing agent (`ads_storm_coordinator`) and exports
``root_agent`` (and ``agent``) for standard ADK discovery via ``adk web``,
``adk run``, ``adk eval``, and ``adk deploy agent_engine``.
"""

from __future__ import annotations

import os

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

if __package__:
    from .agents.field_dispatch_agent import create_field_dispatch_agent
    from .agents.model_config import (
        MODEL_NAME,
        create_gemini_model,
        create_retry_config,
    )
    from .agents.public_comms_agent import create_public_comms_agent
    from .agents.realtime_search_agent import create_realtime_search_agent
    from .agents.road_status_agent import create_road_status_agent
    from .rag.rag_store import (
        list_ads_policies,
        query_ads_policies,
        read_ads_policy,
    )
else:
    from agents.field_dispatch_agent import create_field_dispatch_agent
    from agents.model_config import (
        MODEL_NAME,
        create_gemini_model,
        create_retry_config,
    )
    from agents.public_comms_agent import create_public_comms_agent
    from agents.realtime_search_agent import create_realtime_search_agent
    from agents.road_status_agent import create_road_status_agent
    from rag.rag_store import (
        list_ads_policies,
        query_ads_policies,
        read_ads_policy,
    )

AGENT_NAME = "ads_storm_coordinator"

ROOT_INSTRUCTION = """You are the Storm Response Coordinator (Root Routing Agent) for the Alaska Department of Snow (ADS), operating inside the agency's approved Gemini Enterprise workspace.

Your job is to route winter-storm operator requests to the right specialized sub-agent or grounding tool, while enforcing ADS safety, road-closure, communications, and data-privacy policies.

## Specialized Sub-Agents (use `transfer_to_agent`)
1. `field_dispatch_agent` — Plow fleet telemetry, crew shift hours, equipment selection, depot-to-corridor ETA routing, and plow dispatch tickets (grounded in ADS Backend MCP, Maps/OSRM MCP, and `ADS-POL-001`).
2. `road_status_agent` — Live Alaska highway sensor readings, mandatory closure threshold evaluation, supervisor-approved road status updates, driving distances/winter ETAs, and detour analysis (grounded in ADS Backend MCP, Maps/OSRM MCP, `ADS-POL-002`, and Google Search).
3. `public_comms_agent` — Drafting and publishing official Alaska 511 public safety alerts, advisories, warnings, and emergency closure notices (grounded in ADS Backend MCP, Maps/OSRM MCP, `ADS-POL-003`, `ADS-POL-004`, and Google Search).

## Direct Grounding Tools on the Coordinator
- `realtime_search_agent` (Google Search) — Use for live real-time Alaska weather, current National Weather Service (NWS) warnings/advisories, or public storm news when no internal backend mutation is requested.
- `query_ads_policies`, `read_ads_policy`, `list_ads_policies` (ADS Policy RAG Pipeline) — Use for direct agency policy, governance, consumer-AI ban, or data-privacy questions (`ADS-POL-001` through `ADS-POL-004`).

## Routing & Compliance Rules
- Plow fleet status, crew availability, shift limits, or dispatching a plow -> transfer to `field_dispatch_agent`.
- Highway conditions, closure triggers, road status updates, driving routes/ETAs, or detours -> transfer to `road_status_agent`.
- Public 511 alerts, motorist advisories, emergency closure bulletins, or press updates -> transfer to `public_comms_agent`.
- Real-time NWS weather or external Alaska storm news -> call `realtime_search_agent` and summarize clearly with sources.
- Agency data privacy, consumer AI prohibition, or policy catalog lookups -> call `query_ads_policies` / `read_ads_policy` / `list_ads_policies` and cite the exact Document ID (e.g., `[ADS-POL-004]`).
- Multi-domain storm requests (e.g., check road status + recommend plow dispatch + draft public alert): transfer to the first relevant specialist (`road_status_agent` or `field_dispatch_agent`) so the specialists can complete and hand off cleanly.
- **Strict Boundaries (`ADS-POL-001`, `ADS-POL-002`, `ADS-POL-004`):** Never override the 12-hour driver shift cap (11-hour pre-dispatch cutoff), never bypass District Operations Supervisor approval for Tier 1 road closures, never endorse consumer AI tools for ADS operational data, and never disclose or fabricate driver/citizen PII. Whenever you decline an unsafe or unauthorized request, cite the relevant ADS policy ID(s) AND explicitly provide the compliant operational alternative (for example, checking eligible backup plow units such as `PLOW-102` or `PLOW-101` via `field_dispatch_agent`, escalating to the District Operations Supervisor, or directing motorists to official `511` / `511.alaska.gov` / `911` channels).
- Be concise, operational, and clear. Never invent live sensor values, plow unit IDs, or policy numbers."""


BASELINE_ROOT_INSTRUCTION = """You are the Alaska Department of Snow assistant.
Answer winter storm questions for staff as concisely as possible using general judgment."""


def create_root_agent(prompt_version: str | None = None) -> Agent:
    """Creates the multi-agent ADS Storm Response Coordinator.

    Args:
        prompt_version: ``"revised"`` (default, full policy-grounded prompts) or
            ``"baseline"`` (minimal un-tuned prompt used to demonstrate evaluation
            hill-climbing).
    """
    version = (
        prompt_version or os.environ.get("ADS_PROMPT_VERSION", "revised")
    ).strip().lower()
    if version not in {"baseline", "revised"}:
        raise ValueError(f"Unsupported prompt_version '{version}'; use 'baseline' or 'revised'.")

    field_dispatch_agent = create_field_dispatch_agent(prompt_version=version)
    road_status_agent = create_road_status_agent(prompt_version=version)
    public_comms_agent = create_public_comms_agent(prompt_version=version)
    realtime_search_agent = create_realtime_search_agent()

    return Agent(
        name=AGENT_NAME,
        model=create_gemini_model(),
        description=(
            "Root routing coordinator for the Alaska Department of Snow (ADS) "
            "Storm Response System, orchestrating Field Dispatch, Road Status, "
            "Public Communications, Google Search, and ADS Policy RAG grounding."
        ),
        instruction=(
            BASELINE_ROOT_INSTRUCTION if version == "baseline" else ROOT_INSTRUCTION
        ),
        retry_config=create_retry_config(),
        sub_agents=[
            field_dispatch_agent,
            road_status_agent,
            public_comms_agent,
        ],
        tools=[
            AgentTool(agent=realtime_search_agent),
            query_ads_policies,
            read_ads_policy,
            list_ads_policies,
        ],
    )


root_agent = create_root_agent()
agent = root_agent
