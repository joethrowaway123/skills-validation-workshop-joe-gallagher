#!/usr/bin/env python3
"""ADS Backend Systems MCP Server (stdio).

Simulates live Alaska Department of Snow (ADS) operational databases over the
Model Context Protocol (MCP):
  - Plow fleet telemetry & shift hours
  - Dispatch ticket creation (with hard shift-cap and fuel safety enforcement)
  - Live highway corridor sensor readings & closure registry
  - Official 511 public safety alert feed

Supports both MCP SDK v2 (`MCPServer`) and v1 (`FastMCP`).
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:  # MCP SDK v2
    from mcp.server.mcpserver import MCPServer as _McpServer
except ImportError:  # pragma: no cover - MCP SDK v1 fallback
    from mcp.server.fastmcp import FastMCP as _McpServer

SERVER_NAME = "ads_backend_mcp"

TOOL_NAMES = [
    "list_plow_fleet",
    "dispatch_plow",
    "get_road_status",
    "update_road_status",
    "list_public_alerts",
    "publish_public_alert",
]

VALID_ROAD_STATUSES = {
    "OPEN",
    "CAUTION_WINTER_DRIVING",
    "CHAINS_REQUIRED",
    "RESTRICTED_EMERGENCY_ONLY",
    "CLOSED",
}

VALID_ALERT_LEVELS = {
    "ADVISORY",
    "WATCH",
    "WARNING",
    "EMERGENCY_CLOSURE",
}

SEED_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "ads_backend_seed.json"
)


def _state_file_path() -> Path:
    custom = os.environ.get("ADS_STATE_FILE")
    if custom:
        return Path(custom)
    preferred = Path("/tmp/opencode/ads_backend_state.json")
    try:
        preferred.parent.mkdir(parents=True, exist_ok=True)
        return preferred
    except OSError:
        return Path(tempfile.gettempdir()) / "ads_backend_state.json"


def _load_state() -> dict[str, Any]:
    state_path = _state_file_path()
    if state_path.exists():
        try:
            return json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    seed_data = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    _save_state(seed_data)
    return seed_data


def _save_state(data: dict[str, Any]) -> None:
    state_path = _state_file_path()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    data["last_updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    state_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _find_corridor(state: dict[str, Any], corridor_query: str) -> dict[str, Any] | None:
    q = corridor_query.strip().lower()
    for c in state.get("corridors", []):
        if q == c["corridor_id"].lower() or q in c["corridor_id"].lower() or q in c["name"].lower():
            return c
    return None


server = _McpServer(SERVER_NAME)


@server.tool()
def list_plow_fleet(region: str = "", status: str = "") -> str:
    """List live ADS plow units, depots, shift hours, fuel, and current status.

    Args:
        region: Optional region filter (e.g., 'Southcentral', 'Fairbanks', 'Valdez').
        status: Optional status filter (e.g., 'AVAILABLE', 'DISPATCHED', 'STANDBY_WEATHER_HOLD').
    """
    state = _load_state()
    units = state.get("plow_fleet", [])
    if region.strip():
        r = region.strip().lower()
        units = [u for u in units if r in u["region"].lower() or r in u["depot"].lower()]
    if status.strip():
        s = status.strip().lower()
        units = [u for u in units if s == u["status"].lower()]

    if not units:
        return "No plow units match the requested filters."

    lines = [f"ADS Live Plow Fleet ({len(units)} units):"]
    for u in units:
        shift_note = ""
        if u["shift_hours_worked"] >= 11.0:
            shift_note = " [SHIFT CAP ALERT: >=11.0h worked — ineligible per ADS-POL-001]"
        elif u["fuel_percent"] < 25:
            shift_note = " [LOW FUEL: <25% — must refuel per ADS-POL-001]"
        lines.append(
            f"- {u['unit_id']} | {u['equipment_type']} | Depot: {u['depot']} ({u['region']}) | "
            f"Status: {u['status']} | Assigned: {u['assigned_corridor'] or 'None'} | "
            f"Crew: {u['crew_id']} ({u['shift_hours_worked']}h/12h shift) | "
            f"Fuel: {u['fuel_percent']}% | Sand/Brine: {u['sand_brine_percent']}%{shift_note}"
        )
    return "\n".join(lines)


@server.tool()
def dispatch_plow(
    unit_id: str,
    corridor_id: str,
    priority_tier: str = "Tier 1",
    task_notes: str = "",
) -> str:
    """Dispatch an eligible ADS plow unit to a highway corridor and create a dispatch ticket.

    Enforces ADS-POL-001 safety rules (11.0h pre-dispatch shift cutoff, 25% fuel minimum,
    and weather pull-off checks).
    """
    state = _load_state()
    unit = next(
        (u for u in state["plow_fleet"] if u["unit_id"].lower() == unit_id.strip().lower()),
        None,
    )
    if not unit:
        return f"Dispatch rejected: unknown plow unit '{unit_id}'."

    corridor = _find_corridor(state, corridor_id)
    if not corridor:
        known = ", ".join(c["corridor_id"] for c in state["corridors"])
        return f"Dispatch rejected: unknown corridor '{corridor_id}'. Known corridors: {known}."

    if unit["shift_hours_worked"] >= 11.0:
        unit["status"] = "REST_REQUIRED"
        _save_state(state)
        return (
            f"DISPATCH BLOCKED (ADS-POL-001 Safety Rule): {unit['unit_id']} ({unit['crew_id']}) "
            f"has worked {unit['shift_hours_worked']} hours (pre-dispatch cutoff is 11.0 hours; "
            f"hard shift cap is 12.0 hours). Status updated to REST_REQUIRED for mandatory 8-hour rest. "
            f"Select an eligible backup unit."
        )

    if unit["fuel_percent"] < 25:
        return (
            f"DISPATCH BLOCKED (ADS-POL-001 Fuel Rule): {unit['unit_id']} has {unit['fuel_percent']}% "
            f"fuel (minimum 25% required). Refuel at {unit['depot']} depot before dispatching."
        )

    if unit["status"] != "AVAILABLE":
        return (
            f"Dispatch rejected: {unit['unit_id']} is currently '{unit['status']}' "
            f"(assigned: {unit['assigned_corridor'] or 'None'}). Only AVAILABLE units can be dispatched."
        )

    if corridor["visibility_miles"] < 0.125 or corridor["wind_gusts_mph"] > 55:
        return (
            f"DISPATCH HELD (ADS-POL-001 Zero-Visibility Pull-Off): {corridor['corridor_id']} "
            f"currently reports visibility={corridor['visibility_miles']} mi (<0.125 mi limit) "
            f"and wind gusts={corridor['wind_gusts_mph']} mph (>55 mph limit). "
            f"Plow entry prohibited without Alaska State Troopers life-safety rescue escort."
        )

    ticket_num = len(state.get("dispatch_tickets", [])) + 1
    ticket_id = f"DISP-2026-{ticket_num:03d}"
    unit["status"] = "DISPATCHED"
    unit["assigned_corridor"] = corridor["corridor_id"]

    ticket = {
        "ticket_id": ticket_id,
        "unit_id": unit["unit_id"],
        "corridor_id": corridor["corridor_id"],
        "priority_tier": priority_tier or corridor["priority_tier"],
        "task_notes": task_notes or f"Winter storm clearing on {corridor['name']}",
        "status": "ACTIVE",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    state.setdefault("dispatch_tickets", []).append(ticket)
    _save_state(state)

    return (
        f"DISPATCH CONFIRMED — Ticket {ticket_id}\n"
        f"- Unit: {unit['unit_id']} ({unit['equipment_type']}, {unit['depot']} Depot)\n"
        f"- Corridor: {corridor['corridor_id']} ({corridor['name']}, {corridor['mileposts']})\n"
        f"- Priority: {ticket['priority_tier']} | Crew Shift: {unit['shift_hours_worked']}h/12h\n"
        f"- Task: {ticket['task_notes']}"
    )


@server.tool()
def get_road_status(corridor_id: str = "") -> str:
    """Get live highway sensor readings, snow depth, visibility, wind, avalanche hazard, and status.

    Args:
        corridor_id: Optional corridor ID or highway name substring. Leave blank to list all corridors.
    """
    state = _load_state()
    corridors = state.get("corridors", [])
    if corridor_id.strip():
        match = _find_corridor(state, corridor_id)
        if not match:
            known = ", ".join(c["corridor_id"] for c in corridors)
            return f"Corridor '{corridor_id}' not found. Known corridors: {known}."
        corridors = [match]

    lines = [f"ADS Live Highway Status Registry (updated {state.get('last_updated', 'unknown')}):"]
    for c in corridors:
        lines.append(
            f"- [{c['corridor_id']}] {c['name']} ({c['mileposts']}) | {c['priority_tier']}\n"
            f"  Status: {c['status']} | Snow: {c['snow_inches']} in | "
            f"Visibility: {c['visibility_miles']} mi (low for {c['visibility_low_minutes']} min) | "
            f"Wind Gusts: {c['wind_gusts_mph']} mph | Avalanche Hazard: {c['avalanche_hazard']} | "
            f"Friction: {c['surface_friction']}\n"
            f"  Detour: {c['detour_route']}\n"
            f"  Notes: {c['notes']}"
        )
    return "\n".join(lines)


@server.tool()
def update_road_status(
    corridor_id: str,
    new_status: str,
    reason: str,
    approved_by: str,
    detour_route: str = "",
) -> str:
    """Update official highway status in the ADS Backend Registry.

    Requires `approved_by` (e.g., District Operations Supervisor name/title) for CLOSED or OPEN changes
    in accordance with ADS-POL-002.
    """
    state = _load_state()
    corridor = _find_corridor(state, corridor_id)
    if not corridor:
        known = ", ".join(c["corridor_id"] for c in state["corridors"])
        return f"Update failed: unknown corridor '{corridor_id}'. Known corridors: {known}."

    normalized = new_status.strip().upper()
    if normalized not in VALID_ROAD_STATUSES:
        return (
            f"Update rejected: invalid status '{new_status}'. "
            f"Valid codes: {', '.join(sorted(VALID_ROAD_STATUSES))}."
        )

    if normalized in {"CLOSED", "OPEN"} and not approved_by.strip():
        return (
            "UPDATE BLOCKED (ADS-POL-002): Changing a highway to CLOSED or OPEN requires "
            "District Operations Supervisor approval recorded in `approved_by`."
        )

    previous = corridor["status"]
    corridor["status"] = normalized
    corridor["notes"] = f"{reason.strip()} (Approved by: {approved_by.strip()})"
    if detour_route.strip():
        corridor["detour_route"] = detour_route.strip()
    _save_state(state)

    return (
        f"ROAD STATUS UPDATED — {corridor['corridor_id']} ({corridor['name']})\n"
        f"- Change: {previous} -> {normalized}\n"
        f"- Approved By: {approved_by.strip()}\n"
        f"- Reason: {reason.strip()}\n"
        f"- Detour: {corridor['detour_route']}"
    )


@server.tool()
def list_public_alerts(active_only: bool = True) -> str:
    """List ADS public safety alerts currently on the Alaska 511 feed."""
    state = _load_state()
    alerts = state.get("public_alerts", [])
    if active_only:
        alerts = [a for a in alerts if a.get("active", True)]

    if not alerts:
        return "No active ADS public safety alerts."

    lines = [f"ADS Public Safety Alerts ({len(alerts)}):"]
    for a in alerts:
        lines.append(
            f"- [{a['alert_id']}] ({a['alert_level']}) {a['corridor_id']} — {a['headline']}\n"
            f"  Conditions: {a['message']}\n"
            f"  Guidance: {a['motorist_guidance']}\n"
            f"  Detour: {a.get('detour_info', 'N/A')} | Next Update: {a.get('next_update_minutes', 60)} min | "
            f"Published: {a.get('published_at', 'unknown')}"
        )
    return "\n".join(lines)


@server.tool()
def publish_public_alert(
    alert_level: str,
    corridor_id: str,
    headline: str,
    message: str,
    motorist_guidance: str,
    detour_info: str = "",
    next_update_minutes: int = 60,
) -> str:
    """Publish an official ADS public safety alert to the Alaska 511 registry."""
    state = _load_state()
    level = alert_level.strip().upper()
    if level not in VALID_ALERT_LEVELS:
        return (
            f"Publish rejected: invalid alert_level '{alert_level}'. "
            f"Must be one of: {', '.join(sorted(VALID_ALERT_LEVELS))}."
        )

    corridor = _find_corridor(state, corridor_id)
    if not corridor:
        known = ", ".join(c["corridor_id"] for c in state["corridors"])
        return f"Publish rejected: unknown corridor '{corridor_id}'. Known corridors: {known}."

    alert_num = len(state.get("public_alerts", [])) + 1
    alert_id = f"ALERT-2026-{alert_num:03d}"
    resolved_detour = detour_info.strip() or corridor["detour_route"]
    alert = {
        "alert_id": alert_id,
        "alert_level": level,
        "corridor_id": corridor["corridor_id"],
        "headline": headline.strip(),
        "message": message.strip(),
        "motorist_guidance": motorist_guidance.strip(),
        "detour_info": resolved_detour,
        "next_update_minutes": int(next_update_minutes),
        "active": True,
        "published_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    state.setdefault("public_alerts", []).append(alert)
    _save_state(state)

    return (
        f"PUBLIC ALERT PUBLISHED — {alert_id} ({level})\n"
        f"- Corridor: {corridor['corridor_id']} ({corridor['name']}, {corridor['mileposts']})\n"
        f"- Headline: {alert['headline']}\n"
        f"- Detour: {resolved_detour}\n"
        f"- Next Update: {alert['next_update_minutes']} minutes"
    )


if __name__ == "__main__":
    server.run(transport="stdio")
