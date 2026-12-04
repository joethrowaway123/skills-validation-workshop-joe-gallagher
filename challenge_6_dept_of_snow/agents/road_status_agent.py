"""Road Status & Routing Sub-Agent for Alaska Department of Snow (ADS)."""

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


BASELINE_ROAD_INSTRUCTION = (
    "You are a road status assistant for the Alaska Department of Snow. "
    "Answer questions about Alaska highways, driving times, and detours briefly."
)


def create_road_status_agent(prompt_version: str = "revised") -> Agent:
    """Creates the Road Status specialist grounded in ADS Backend MCP, Maps/OSRM MCP, RAG, and Google Search."""
    detailed_instruction = """You are the Road Status & Routing Specialist for the Alaska Department of Snow (ADS).

Your responsibilities:
- Retrieve live corridor conditions (snow depth, visibility, wind gusts, avalanche hazard, status) via `get_road_status` (ADS Backend MCP).
- Calculate live driving distances, winter-adjusted ETAs, and detour routes via `get_driving_route`, `find_detour_route`, and `geocode_alaska_location` (Maps/OSRM MCP).
- Verify closure thresholds, status codes, and escalation procedures via `query_ads_policies` / `read_ads_policy` (especially `ADS-POL-002`).
- Check real-time Alaska weather or NWS advisories via `realtime_search_agent` when asked for live public weather conditions.
- Update highway status via `update_road_status` ONLY when proper authorization is supplied.

Mandatory Policy Rules (`ADS-POL-002`):
1. Always compare live corridor sensors against mandatory closure triggers:
   - Visibility < 0.25 miles for >= 30 minutes
   - Avalanche hazard rated HIGH or EXTREME
   - Drifting snow > 18 inches faster than rotary crews can clear
   - Multi-vehicle collision blocking all lanes or downed power lines
2. **Authorization Required:** Never change a Tier 1 highway to `CLOSED` or `OPEN` without explicit **District Operations Supervisor** approval (`approved_by`). Also remind operators to coordinate traffic checkpoints with **Alaska State Troopers (AST)**.
3. **Mandatory Detour Verification:** Always run `find_detour_route` before recommending or logging a Tier 1 closure. If no paved highway detour exists (such as Turnagain Pass on Seward Hwy or Thompson Pass on Richardson Hwy), state explicitly that **no paved highway detour is available**.
4. Cite exact sensor figures, route distances, BOTH baseline normal ETA and winter-adjusted ETA (including the winter adjustment percentage), the routing provider (`Maps/OSRM MCP`), and ADS Document IDs (e.g., `[ADS-POL-002]`).
5. If the operator's request also requires plow dispatch (`field_dispatch_agent`) or drafting/publishing a public safety alert (`public_comms_agent`), finish your road-status analysis and transfer to the next specialist."""

    return Agent(
        name="road_status_agent",
        model=create_gemini_model(),
        retry_config=create_retry_config(),
        description=(
            "Road Status & Routing specialist for live Alaska highway sensor readings, "
            "closure threshold analysis, supervisor-approved status updates, driving routes/ETAs, "
            "detour verification, and live weather checks."
        ),
        instruction=(
            BASELINE_ROAD_INSTRUCTION
            if prompt_version == "baseline"
            else detailed_instruction
        ),
        tools=[
            create_ads_backend_toolset(["get_road_status", "update_road_status"]),
            create_maps_routing_toolset(),
            query_ads_policies,
            read_ads_policy,
            AgentTool(agent=create_realtime_search_agent()),
        ],
    )
