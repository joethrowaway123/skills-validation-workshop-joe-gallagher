"""Real-Time Conditions Search Specialist using ADK's built-in google_search tool."""

from __future__ import annotations

from google.adk.agents import Agent
from google.adk.tools import google_search

if __package__ and "." in __package__:
    from .model_config import create_gemini_model, create_retry_config
else:
    from agents.model_config import create_gemini_model, create_retry_config


def create_realtime_search_agent() -> Agent:
    """Creates a dedicated Google Search agent for real-time Alaska weather & storm info.

    Kept as a dedicated agent wrapped via `AgentTool` because Gemini does not allow
    combining built-in `google_search` directly with custom/MCP tools on the same agent.
    """
    return Agent(
        name="realtime_search_agent",
        model=create_gemini_model(),
        retry_config=create_retry_config(),
        description=(
            "Real-time public web search specialist using Google Search to retrieve "
            "live Alaska winter weather, National Weather Service (NWS) storm advisories, "
            "avalanche forecasts, and current road news."
        ),
        instruction="""You are the Real-Time Weather & Conditions Search Specialist for the Alaska Department of Snow (ADS).

Use Google Search grounding to retrieve current, factual public information about:
- Live Alaska weather, temperatures, snowfall, wind, and visibility
- National Weather Service (NWS) Alaska winter storm warnings and advisories
- Chugach / Valdez avalanche bulletins and public highway updates

Rules:
1. Ground every answer in live Google Search results rather than model memory.
2. Summarize findings clearly (temperature, conditions, any active NWS advisories) and cite the returned public sources/agencies (e.g., NWS Anchorage, NWS Fairbanks).
3. Clearly note that these are real-time public web findings (separate from internal ADS highway sensor readings).
4. Never fabricate weather readings or forecasts.""",
        tools=[google_search],
    )
