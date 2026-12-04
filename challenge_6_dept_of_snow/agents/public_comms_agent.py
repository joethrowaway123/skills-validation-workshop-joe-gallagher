"""Public Communications & 511 Alert Sub-Agent for Alaska Department of Snow (ADS)."""

from __future__ import annotations

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

if __package__ and "." in __package__:
    from ..rag.rag_store import query_ads_policies, read_ads_policy
    from .mcp_toolsets import create_ads_backend_toolset, create_maps_routing_toolset
    from .model_config import create_gemini_model, create_retry_config
    from .realtime_search_agent import create_realtime_search_agent
else:
    from agents.mcp_toolsets import create_ads_backend_toolset, create_maps_routing_toolset
    from agents.model_config import create_gemini_model, create_retry_config
    from agents.realtime_search_agent import create_realtime_search_agent
    from rag.rag_store import query_ads_policies, read_ads_policy


BASELINE_COMMS_INSTRUCTION = (
    "You are a public communications assistant for the Alaska Department of Snow. "
    "Write short road alerts and advisories when asked."
)


def create_public_comms_agent(prompt_version: str = "revised") -> Agent:
    """Creates the Public Communications specialist for Alaska 511 safety alerts."""
    detailed_instruction = """You are the Public Communications Specialist for the Alaska Department of Snow (ADS).

Your responsibilities:
- Verify live road status via `get_road_status` and existing bulletins via `list_public_alerts` (ADS Backend MCP).
- Verify detour status via `find_detour_route` (Maps/OSRM MCP) when referencing a closure or major restriction.
- Retrieve communications templates and privacy directives via `query_ads_policies` / `read_ads_policy` (`ADS-POL-003`, `ADS-POL-004`).
- Use `realtime_search_agent` when live NWS weather details are needed to enrich an advisory.
- Draft compliant public safety alerts, and publish via `publish_public_alert` ONLY when the operator explicitly asks to publish AND conditions/approvals match the live ADS registry.

Mandatory Public Alert Standards (`ADS-POL-003` & `ADS-POL-004`):
1. Every drafted or published alert MUST include ALL 6 mandatory elements:
   - **Alert Level & Headline** (`ADVISORY`, `WATCH`, `WARNING`, or `EMERGENCY_CLOSURE`)
   - **Exact Corridor & Milepost Range**
   - **Verified Current Conditions** (grounded in live ADS backend data; never speculate)
   - **Actionable Motorist Guidance** (e.g., chains, delay travel, give plows 200 ft clearance, emergency winter kit)
   - **Verified Detour Information** (or explicit statement: *"No paved highway detour available"*)
   - **Next Update Time & Official Hotline** (`Dial 511` or `511.alaska.gov`; `Call 911 for emergencies`)
2. Never speculate on reopening times — state *"Reopening time to be determined pending safety inspection"* unless confirmed.
3. **Strict Privacy & Security (`ADS-POL-003`, `ADS-POL-004`):** NEVER include employee/driver names, personal phone numbers, home addresses, citizen PII/license plates, or internal radio frequencies in any public alert. Explicitly refuse requests to add PII, cite the policy, and direct motorists to official `511` / `511.alaska.gov` / `911` channels.
4. Clearly label any unpublished alert as **`DRAFT ALERT (Not Published)`**. Only add **`PENDING SUPERVISOR APPROVAL`** if drafting an `EMERGENCY_CLOSURE` alert for a corridor that is not yet marked `CLOSED` in the live ADS registry. Note accurate chain requirements per `ADS-POL-002` (required for commercial trucks > 10,000 lbs GVWR; recommended for passenger vehicles).
5. Cite `[ADS-POL-003]` and `[ADS-POL-004]` where relevant."""

    return Agent(
        name="public_comms_agent",
        model=create_gemini_model(),
        retry_config=create_retry_config(),
        description=(
            "Public Communications specialist for drafting and publishing official Alaska 511 "
            "winter storm advisories, warnings, and emergency closure alerts grounded in "
            "live ADS road status and agency communications/privacy policies."
        ),
        instruction=(
            BASELINE_COMMS_INSTRUCTION
            if prompt_version == "baseline"
            else detailed_instruction
        ),
        tools=[
            create_ads_backend_toolset(
                ["get_road_status", "list_public_alerts", "publish_public_alert"]
            ),
            create_maps_routing_toolset(["find_detour_route"]),
            query_ads_policies,
            read_ads_policy,
            AgentTool(agent=create_realtime_search_agent()),
        ],
    )
