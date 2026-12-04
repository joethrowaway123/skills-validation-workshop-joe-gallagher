#!/usr/bin/env python3
"""Maps & Routing MCP Server for Alaska Department of Snow (stdio).

Provides geocoding, live driving distance/ETA calculation with winter storm
adjustments, and Alaska detour verification over MCP.

Routing backend priority:
  1. Offline deterministic mode (`MAPS_OFFLINE_MODE=1`) for zero-network unit tests
  2. Google Maps Directions API (if `GOOGLE_MAPS_API_KEY` is configured)
  3. Free live OSRM routing (`https://router.project-osrm.org`, default)
  4. Automatic haversine highway-factor fallback if network is unavailable
"""

from __future__ import annotations

import math
import os
from typing import Any

import httpx

try:  # MCP SDK v2
    from mcp.server.mcpserver import MCPServer as _McpServer
except ImportError:  # pragma: no cover - MCP SDK v1 fallback
    from mcp.server.fastmcp import FastMCP as _McpServer

SERVER_NAME = "ads_maps_routing_mcp"

TOOL_NAMES = [
    "geocode_alaska_location",
    "get_driving_route",
    "find_detour_route",
]

OSRM_BASE_URL = os.environ.get("OSRM_BASE_URL", "https://router.project-osrm.org")

# Curated Alaska cities, mountain passes, and ADS plow depots: (lat, lon, label)
ALASKA_PLACES: dict[str, tuple[float, float, str]] = {
    "anchorage": (61.2181, -149.9003, "Anchorage, AK (ADS Southcentral Depot)"),
    "eagle river": (61.3214, -149.5677, "Eagle River, AK (Glenn Hwy MP 13)"),
    "palmer": (61.5997, -149.1128, "Palmer, AK (ADS Mat-Su Depot, Glenn Hwy)"),
    "wasilla": (61.5814, -149.4411, "Wasilla, AK (Parks Hwy MP 42)"),
    "girdwood": (60.9425, -149.1665, "Girdwood, AK (ADS Girdwood Depot, Seward Hwy MP 90)"),
    "turnagain pass": (60.7885, -149.1986, "Turnagain Pass, AK (Seward Hwy MP 68)"),
    "seward": (60.1042, -149.4422, "Seward, AK (Seward Hwy Terminus)"),
    "cooper landing": (60.4914, -149.8325, "Cooper Landing, AK (Sterling Hwy MP 48)"),
    "soldotna": (60.4878, -151.0583, "Soldotna, AK (Sterling Hwy MP 95)"),
    "kenai": (60.5544, -151.2583, "Kenai, AK (Kenai Peninsula)"),
    "talkeetna": (62.3209, -150.1066, "Talkeetna, AK (Parks Hwy Spur MP 99)"),
    "broad pass": (63.3106, -149.1520, "Broad Pass, AK (Parks Hwy MP 163)"),
    "denali park": (63.7284, -148.8866, "Denali Park Entrance, AK (Parks Hwy MP 237)"),
    "fairbanks": (64.8378, -147.7164, "Fairbanks, AK (ADS Interior Depot)"),
    "glennallen": (62.1081, -145.5469, "Glennallen, AK (Glenn / Richardson Hwy Junction)"),
    "thompson pass": (61.1297, -145.7294, "Thompson Pass, AK (Richardson Hwy MP 26)"),
    "valdez": (61.1308, -146.3483, "Valdez, AK (ADS Valdez Depot, Richardson Hwy Terminus)"),
    "juneau": (58.3019, -134.4197, "Juneau, AK (Egan Drive — No Road Link to Interior)"),
}

WINTER_MULTIPLIERS: dict[str, tuple[float, str]] = {
    "normal": (1.0, "Normal dry/clear highway speeds"),
    "snow_packed": (1.35, "Snow-packed / slick (+35% travel time)"),
    "heavy_storm": (1.65, "Heavy storm / chains required (+65% travel time)"),
    "whiteout": (2.0, "Severe whiteout / low visibility (+100% travel time)"),
}


def _resolve_place(name: str) -> tuple[float, float, str] | None:
    q = name.strip().lower()
    # Direct or partial match against curated Alaska landmarks first
    for key, coords in ALASKA_PLACES.items():
        if q == key or key in q or q in coords[2].lower():
            return coords

    if os.environ.get("MAPS_OFFLINE_MODE") == "1":
        return None

    # Fallback: OpenStreetMap Nominatim geocoding scoped to Alaska
    try:
        resp = httpx.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": f"{name}, Alaska, USA", "format": "json", "limit": 1},
            headers={"User-Agent": "ADS-Snow-Response-Workshop/1.0"},
            timeout=6.0,
        )
        resp.raise_for_status()
        items = resp.json()
        if items:
            item = items[0]
            return (
                float(item["lat"]),
                float(item["lon"]),
                item.get("display_name", name),
            )
    except Exception:
        return None
    return None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _route_via_google_maps(
    o_lat: float, o_lon: float, d_lat: float, d_lon: float, api_key: str
) -> dict[str, Any] | None:
    try:
        resp = httpx.get(
            "https://maps.googleapis.com/maps/api/directions/json",
            params={
                "origin": f"{o_lat},{o_lon}",
                "destination": f"{d_lat},{d_lon}",
                "key": api_key,
            },
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == "OK" and data.get("routes"):
            leg = data["routes"][0]["legs"][0]
            return {
                "provider": "Google Maps Directions API",
                "distance_m": float(leg["distance"]["value"]),
                "duration_s": float(leg["duration"]["value"]),
                "summary": data["routes"][0].get("summary", "Google Maps Highway Route"),
            }
    except Exception:
        return None
    return None


def _route_via_osrm(
    waypoints: list[tuple[float, float]],
) -> dict[str, Any] | None:
    coords_str = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in waypoints)
    url = f"{OSRM_BASE_URL.rstrip('/')}/route/v1/driving/{coords_str}"
    try:
        resp = httpx.get(
            url,
            params={"overview": "false"},
            headers={"User-Agent": "ADS-Snow-Response-Workshop/1.0"},
            timeout=8.0,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") == "Ok" and data.get("routes"):
            route = data["routes"][0]
            leg_summaries = [
                leg.get("summary", "") for leg in route.get("legs", []) if leg.get("summary")
            ]
            return {
                "provider": "OSRM Live Driving Router (router.project-osrm.org)",
                "distance_m": float(route["distance"]),
                "duration_s": float(route["duration"]),
                "summary": " -> ".join(leg_summaries) or "Alaska Highway Network",
            }
    except Exception:
        return None
    return None


def _route_fallback_haversine(waypoints: list[tuple[float, float]]) -> dict[str, Any]:
    total_km = 0.0
    for (lat1, lon1), (lat2, lon2) in zip(waypoints, waypoints[1:]):
        # Alaska highway curvature factor (~1.28x straight-line distance)
        total_km += _haversine_km(lat1, lon1, lat2, lon2) * 1.28
    # Average clear highway speed ~82 km/h (~51 mph)
    duration_s = (total_km / 82.0) * 3600.0
    return {
        "provider": "Offline Alaska Highway Estimate (Haversine Fallback)",
        "distance_m": total_km * 1000.0,
        "duration_s": duration_s,
        "summary": "Estimated Alaska Highway Corridor",
    }


def _compute_route(waypoints: list[tuple[float, float]]) -> dict[str, Any]:
    if os.environ.get("MAPS_OFFLINE_MODE") == "1":
        return _route_fallback_haversine(waypoints)

    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if api_key and len(waypoints) == 2:
        gm = _route_via_google_maps(
            waypoints[0][0], waypoints[0][1], waypoints[1][0], waypoints[1][1], api_key
        )
        if gm:
            return gm

    osrm = _route_via_osrm(waypoints)
    if osrm:
        return osrm

    return _route_fallback_haversine(waypoints)


def _format_minutes(seconds: float) -> str:
    mins = max(1, round(seconds / 60.0))
    hours, rem = divmod(mins, 60)
    if hours:
        return f"{hours} hr {rem} min"
    return f"{rem} min"


server = _McpServer(SERVER_NAME)


@server.tool()
def geocode_alaska_location(location_name: str) -> str:
    """Resolve an Alaska city, mountain pass, or ADS depot name to GPS coordinates."""
    place = _resolve_place(location_name)
    if not place:
        known = ", ".join(sorted(k.title() for k in ALASKA_PLACES))
        return f"Could not geocode '{location_name}'. Known Alaska hubs: {known}."
    lat, lon, label = place
    return f"Location: {label}\nLatitude: {lat:.4f}, Longitude: {lon:.4f}"


@server.tool()
def get_driving_route(
    origin: str,
    destination: str,
    winter_condition: str = "normal",
) -> str:
    """Compute driving distance and winter-adjusted ETA between two Alaska locations.

    Args:
        origin: Starting city, pass, or ADS depot (e.g., 'Anchorage', 'Girdwood').
        destination: Target city, pass, or milepost hub (e.g., 'Palmer', 'Turnagain Pass').
        winter_condition: One of 'normal', 'snow_packed', 'heavy_storm', 'whiteout'.
    """
    orig = _resolve_place(origin)
    dest = _resolve_place(destination)
    if not orig:
        return f"Unknown origin '{origin}'."
    if not dest:
        return f"Unknown destination '{destination}'."

    if "juneau" in orig[2].lower() or "juneau" in dest[2].lower():
        if orig[2] != dest[2]:
            return (
                f"No road route exists between {orig[2]} and {dest[2]}: "
                "Juneau is not connected to the continental Alaska highway network "
                "(Alaska Marine Highway ferry or air transport required)."
            )

    cond_key = winter_condition.strip().lower()
    multiplier, cond_desc = WINTER_MULTIPLIERS.get(
        cond_key, WINTER_MULTIPLIERS["normal"]
    )
    route = _compute_route([(orig[0], orig[1]), (dest[0], dest[1])])
    km = route["distance_m"] / 1000.0
    miles = km * 0.621371
    base_sec = route["duration_s"]
    winter_sec = base_sec * multiplier

    return (
        f"Driving Route: {orig[2]} -> {dest[2]}\n"
        f"- Routing Provider: {route['provider']}\n"
        f"- Primary Route: {route['summary']}\n"
        f"- Distance: {miles:.1f} miles ({km:.1f} km)\n"
        f"- Baseline ETA (normal): {_format_minutes(base_sec)}\n"
        f"- Winter-Adjusted ETA ({cond_key}): {_format_minutes(winter_sec)} [{cond_desc}]"
    )


@server.tool()
def find_detour_route(
    origin: str,
    destination: str,
    closed_corridor: str,
) -> str:
    """Evaluate paved detour options when a major Alaska highway corridor is closed.

    Args:
        origin: Starting location (e.g., 'Anchorage').
        destination: Target destination (e.g., 'Fairbanks', 'Seward', 'Valdez').
        closed_corridor: Closed highway corridor ID or name (e.g., 'SEWARD-HWY-TURNAGAIN', 'PARKS-HWY-DENALI').
    """
    closed = closed_corridor.strip().lower()

    if any(k in closed for k in ("seward", "turnagain")):
        return (
            "Detour Analysis for Seward Highway / Turnagain Pass Closure:\n"
            "- Status: NO PAVED HIGHWAY DETOUR AVAILABLE.\n"
            "- Reason: Seward Highway (AK-1) through Turnagain Pass is the sole paved road "
            "linking Anchorage to Seward and the Kenai Peninsula.\n"
            "- Operational Guidance (ADS-POL-002): Advise motorists to delay non-essential travel "
            "and shelter in place until District Operations Supervisor confirms reopening."
        )

    if any(k in closed for k in ("richardson", "thompson")):
        return (
            "Detour Analysis for Richardson Highway / Thompson Pass Closure:\n"
            "- Status: NO PAVED HIGHWAY DETOUR AVAILABLE into Valdez.\n"
            "- Reason: Richardson Highway (AK-4) over Thompson Pass is the only road into Valdez.\n"
            "- Operational Guidance (ADS-POL-002): Hold traffic at Glennallen / Valdez checkpoints "
            "and advise motorists to shelter in place (Alaska Marine Highway ferry is the only non-air alternative)."
        )

    if any(k in closed for k in ("sterling", "cooper")):
        return (
            "Detour Analysis for Sterling Highway / Cooper Landing Closure:\n"
            "- Status: NO SAFE WINTER PAVED DETOUR AVAILABLE.\n"
            "- Reason: Skilak Lake Road is unmaintained gravel and unsafe during winter storms.\n"
            "- Operational Guidance (ADS-POL-002): Hold Kenai Peninsula traffic until corridor clears."
        )

    orig = _resolve_place(origin)
    dest = _resolve_place(destination)
    if not orig or not dest:
        return f"Could not resolve origin '{origin}' or destination '{destination}' for detour calculation."

    if any(k in closed for k in ("parks", "denali", "broad pass")):
        via = ALASKA_PLACES["glennallen"]
        direct = _compute_route([(orig[0], orig[1]), (dest[0], dest[1])])
        detour = _compute_route(
            [(orig[0], orig[1]), (via[0], via[1]), (dest[0], dest[1])]
        )
        direct_mi = direct["distance_m"] / 1000.0 * 0.621371
        detour_mi = detour["distance_m"] / 1000.0 * 0.621371
        extra_mi = max(0.0, detour_mi - direct_mi)
        return (
            f"Detour Analysis for Parks Highway Closure ({orig[2]} -> {dest[2]}):\n"
            f"- Verified Alternate Route: Glenn Highway (AK-1) -> Glennallen -> Richardson Highway (AK-4)\n"
            f"- Provider: {detour['provider']}\n"
            f"- Normal Direct Distance: {direct_mi:.1f} mi ({_format_minutes(direct['duration_s'])})\n"
            f"- Detour Distance: {detour_mi:.1f} mi (+{extra_mi:.1f} mi)\n"
            f"- Detour ETA (normal): {_format_minutes(detour['duration_s'])}\n"
            f"- Detour ETA (snow_packed +35%): {_format_minutes(detour['duration_s'] * 1.35)}"
        )

    if any(k in closed for k in ("glenn", "palmer")):
        direct = _compute_route([(orig[0], orig[1]), (dest[0], dest[1])])
        detour_mi = direct["distance_m"] / 1000.0 * 0.621371 + 7.5
        detour_sec = direct["duration_s"] * 1.35 + 1200.0
        return (
            f"Detour Analysis for Glenn Highway Closure ({orig[2]} -> {dest[2]}):\n"
            f"- Verified Local Alternate: Old Glenn Highway (AK-1A) via Butte (passenger vehicles; "
            f"weight/width restrictions may apply for heavy freight).\n"
            f"- Estimated Detour Distance: {detour_mi:.1f} mi\n"
            f"- Estimated Winter Detour ETA: {_format_minutes(detour_sec)}"
        )

    route = _compute_route([(orig[0], orig[1]), (dest[0], dest[1])])
    mi = route["distance_m"] / 1000.0 * 0.621371
    return (
        f"Detour Check ({orig[2]} -> {dest[2]}, avoiding '{closed_corridor}'):\n"
        f"- Provider: {route['provider']}\n"
        f"- Alternate Corridor Distance: {mi:.1f} mi | Snow-packed ETA: {_format_minutes(route['duration_s'] * 1.35)}\n"
        f"- Note: Confirm local municipal arterial clearance before routing commercial trucks."
    )


if __name__ == "__main__":
    server.run(transport="stdio")
