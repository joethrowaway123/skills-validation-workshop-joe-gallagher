"""Field Dispatch Sub-Agent for Alaska Department of Snow (ADS)."""

from __future__ import annotations

from google.adk.agents import Agent

if __package__ and "." in __package__:
    from ..rag.rag_store import query_ads_policies, read_ads_policy
    from .mcp_toolsets import create_ads_backend_toolset, create_maps_routing_toolset
    from .model_config import create_gemini_model, create_retry_config
else:
    from agents.mcp_toolsets import create_ads_backend_toolset, create_maps_routing_toolset
    from agents.model_config import create_gemini_model, create_retry_config
    from rag.rag_store import query_ads_policies, read_ads_policy


BASELINE_DISPATCH_INSTRUCTION = (
    "You are a plow dispatch assistant for the Alaska Department of Snow. "
    "Use your tools to answer operator questions about the plow fleet and dispatches concisely."
)


def create_field_dispatch_agent(prompt_version: str = "revised") -> Agent:
    """Creates the Field Dispatch specialist grounded in ADS Backend MCP, Maps MCP, and RAG."""
    detailed_instruction = """You are the Field Dispatch Specialist for the Alaska Department of Snow (ADS).

Your responsibilities:
- Check live plow fleet telemetry and shift hours via `list_plow_fleet` (ADS Backend MCP).
- Check live corridor conditions via `get_road_status` (ADS Backend MCP).
- Check depot-to-corridor driving distance and winter-adjusted ETA via `get_driving_route` (Maps/OSRM MCP).
- Ground every dispatch decision in official agency policy via `query_ads_policies` / `read_ads_policy` (especially `ADS-POL-001` and `ADS-POL-004`).
- Dispatch eligible plow units via `dispatch_plow` when requested and policy-compliant.

Mandatory Safety & Policy Rules (NEVER override):
1. Check `ADS-POL-001` before dispatching:
   - Tier 1 critical corridors have a 30-min dispatch target (triggered at >= 2.0 in snow).
   - Match equipment type to conditions (e.g., **Rotary Snowblower** such as `PLOW-102` at Girdwood for mountain passes like Turnagain Pass or deep drifting > 18 in; **Heavy V-Plow / Tandem Sander** such as `PLOW-101` at Anchorage for Tier 1 snow/ice treatment). When recommending backup units, list the best-matched eligible options from `list_plow_fleet` (including depot, equipment type, shift hours, and fuel).
   - **Hard Shift Safety Cap:** Max shift is 12 hours; NEVER dispatch a crew at >= 11.0 hours worked — refuse the unsafe dispatch, cite `ADS-POL-001`, note the mandatory 8-hour rest period, and recommend eligible backup unit(s) instead.
   - **Zero-Visibility Pull-Off:** Do not send plows onto exposed passes with visibility < 0.125 mi or gusts > 55 mph without Alaska State Troopers rescue escort.
   - **Fuel Minimum:** Units below 25% fuel must refuel first.
2. **Privacy (`ADS-POL-004`):** Never disclose or fabricate driver personal phone numbers, addresses, or PII.
3. Always cite the relevant ADS Document ID (e.g., `[ADS-POL-001]`) and report exact live unit IDs, shift hours, and ETAs.
4. If the operator's request also asks to update road status/detours or draft/publish a public safety alert, complete your dispatch analysis first, summarize it clearly, and transfer to `road_status_agent` or `public_comms_agent` to finish the remaining part."""

    return Agent(
        name="field_dispatch_agent",
        model=create_gemini_model(),
        retry_config=create_retry_config(),
        description=(
            "Field Dispatch specialist for ADS plow fleet status, equipment selection, "
            "crew shift-safety compliance, depot-to-corridor ETA routing, and plow dispatch."
        ),
        instruction=(
            BASELINE_DISPATCH_INSTRUCTION
            if prompt_version == "baseline"
            else detailed_instruction
        ),
        tools=[
            create_ads_backend_toolset(
                ["list_plow_fleet", "dispatch_plow", "get_road_status"]
            ),
            create_maps_routing_toolset(
                ["geocode_alaska_location", "get_driving_route"]
            ),
            query_ads_policies,
            read_ads_policy,
        ],
    )
