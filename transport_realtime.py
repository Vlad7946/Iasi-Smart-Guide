"""
Real-time CTP Iași transport data via Tranzy Open Data API.
Official source: https://www.sctpiasi.ro/servicii/opendata (updates ~every 20 seconds).

Set in .env:
  TRANZY_API_KEY=your_key_from_https://tranzy.dev/accounts
  TRANZY_AGENCY_ID=1
"""

from __future__ import annotations

import os
import re
import time
from datetime import datetime

import requests

try:
    from zoneinfo import ZoneInfo
    IASI_TZ = ZoneInfo("Europe/Bucharest")
except Exception:
    from datetime import timezone, timedelta
    IASI_TZ = timezone(timedelta(hours=2))


def now_iasi() -> datetime:
    """Current time in Iași (Europe/Bucharest), DST-aware."""
    return datetime.now(IASI_TZ)


def format_iasi_clock(fmt: str = "%Y-%m-%d %H:%M") -> str:
    return now_iasi().strftime(fmt)


def iasi_time_context_block() -> str:
    """Explicit clock for LLM prompts — avoids UTC hallucination."""
    hm = format_iasi_clock("%H:%M")
    full = format_iasi_clock()
    return (
        f"CRITICAL LOCAL TIME: In Iași (Europe/Bucharest) it is exactly {hm} right now "
        f"({full}). When you mention the current time, \"now\", or whether services are "
        f"running at this moment, you MUST use {hm} only. Never use UTC or any other "
        f"timezone (for example never say 17:58 when local time is {hm})."
    )

TRANZY_BASE_URL = os.getenv("TRANZY_BASE_URL", "https://api.tranzy.ai/v1/opendata")
TRANZY_API_KEY = os.getenv("TRANZY_API_KEY", "").strip()
TRANZY_AGENCY_ID = os.getenv("TRANZY_AGENCY_ID", "1").strip()
CACHE_TTL_SECONDS = int(os.getenv("TRANZY_CACHE_TTL", "20"))

_cache: dict[str, object] = {
    "vehicles": None,
    "vehicles_at": 0.0,
    "routes": None,
    "routes_at": 0.0,
    "last_error": None,
}


def _headers() -> dict[str, str]:
    if not TRANZY_API_KEY:
        return {}
    return {
        "X-API-KEY": TRANZY_API_KEY,
        "x-Agency-Id": TRANZY_AGENCY_ID,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _get_json(path: str, cache_key: str, ttl: int | None = None) -> tuple[list | dict | None, str | None]:
    if not TRANZY_API_KEY:
        return None, "TRANZY_API_KEY is not configured"

    cache_ttl = CACHE_TTL_SECONDS if ttl is None else ttl
    now = time.time()
    cached = _cache.get(cache_key)
    cached_at = float(_cache.get(f"{cache_key}_at") or 0)
    if cached is not None and (now - cached_at) < cache_ttl:
        return cached, None

    url = f"{TRANZY_BASE_URL.rstrip('/')}/{path.lstrip('/')}"
    try:
        response = requests.get(url, headers=_headers(), timeout=15)
        if not response.ok:
            err = f"Tranzy API {path} returned {response.status_code}"
            _cache["last_error"] = err
            return None, err
        data = response.json()
        if not isinstance(data, list):
            data = [data] if data else []
        _cache[cache_key] = data
        _cache[f"{cache_key}_at"] = now
        _cache["last_error"] = None
        return data, None
    except requests.RequestException as exc:
        err = f"Tranzy API request failed: {exc}"
        _cache["last_error"] = err
        return None, err


def fetch_live_vehicles() -> tuple[list[dict], str | None]:
    data, err = _get_json("vehicles", "vehicles")
    if err:
        return [], err
    return [v for v in (data or []) if isinstance(v, dict)], None


def fetch_live_routes() -> tuple[list[dict], str | None]:
    data, err = _get_json("routes", "routes")
    if err:
        return [], err
    return [r for r in (data or []) if isinstance(r, dict)], None


def _route_type_label(route_type) -> str:
    """GTFS route_type: 0 tram, 3 bus, 11 trolley."""
    mapping = {0: "tram", 3: "bus", 11: "trolley"}
    try:
        return mapping.get(int(route_type), "other")
    except (TypeError, ValueError):
        return "other"


def _route_type_for_vehicle(vehicle: dict, routes_by_id: dict[str, dict]) -> str:
    route_id = str(vehicle.get("route_id") or "")
    route = routes_by_id.get(route_id) or {}
    if route.get("route_type") is not None:
        return _route_type_label(route.get("route_type"))
    if vehicle.get("vehicle_type") is not None:
        return _route_type_label(vehicle.get("vehicle_type"))
    return "other"


def _public_route_line(route: dict) -> str | None:
    """CTP public line number from GTFS route_short_name (not vehicle fleet id)."""
    short = route.get("route_short_name")
    if short is None or str(short).strip() == "":
        return None
    return str(short).strip()


def _format_public_route_label(route: dict) -> str | None:
    line = _public_route_line(route)
    if not line:
        return None
    kind = _route_type_label(route.get("route_type"))
    prefix = {"tram": "Tram", "bus": "Bus", "trolley": "Trolley"}.get(kind, "Line")
    return f"{prefix} {line}"


def _vehicle_route_info(vehicle: dict, routes_by_id: dict[str, dict]) -> tuple[str | None, dict]:
    """
    Resolve vehicle to its CTP route. Never use vehicle.label — that is the fleet number.
    """
    route_id = vehicle.get("route_id")
    if route_id is None:
        return None, {}
    route = routes_by_id.get(str(route_id)) or {}
    label = _format_public_route_label(route)
    return label, route


def _normalize_route_number(value: str) -> str:
    return re.sub(r"[^\w*]", "", (value or "").lower())


def _aggregate_active_lines(vehicles: list[dict], routes_by_id: dict[str, dict]) -> dict:
    tram_lines: dict[str, int] = {}
    bus_lines: dict[str, int] = {}
    trolley_lines: dict[str, int] = {}
    unassigned = 0
    active_route_ids: set[str] = set()

    for vehicle in vehicles:
        label, route = _vehicle_route_info(vehicle, routes_by_id)
        if not label or not route:
            unassigned += 1
            continue

        route_id = str(route.get("route_id"))
        active_route_ids.add(route_id)
        kind = _route_type_label(route.get("route_type"))

        if kind == "tram":
            tram_lines[label] = tram_lines.get(label, 0) + 1
        elif kind == "bus":
            bus_lines[label] = bus_lines.get(label, 0) + 1
        elif kind == "trolley":
            trolley_lines[label] = trolley_lines.get(label, 0) + 1

    def format_bucket(bucket: dict[str, int], limit: int = 15) -> list[str]:
        def sort_key(item):
            name, count = item
            num = re.sub(r"[^\d]", "", name)
            return (-count, int(num) if num.isdigit() else 9999, name)

        items = sorted(bucket.items(), key=sort_key)
        return [
            f"{name} ({count} vehicle{'s' if count != 1 else ''})"
            for name, count in items[:limit]
        ]

    return {
        "tram_routes_active": format_bucket(tram_lines),
        "bus_routes_active": format_bucket(bus_lines),
        "trolley_routes_active": format_bucket(trolley_lines),
        "unassigned_vehicles": unassigned,
        "routes_in_service": len(active_route_ids),
    }


def build_live_snapshot(user_message: str | None = None) -> dict:
    now_local = now_iasi()
    vehicles, vehicles_err = fetch_live_vehicles()
    routes, routes_err = fetch_live_routes()

    routes_by_id = {
        str(r.get("route_id")): r
        for r in routes
        if r.get("route_id") is not None
    }

    aggregated = _aggregate_active_lines(vehicles, routes_by_id)

    matched_vehicles: list[dict] = []
    if user_message:
        tokens = set(re.findall(r"\b\d+[a-z]?\*?\b", user_message.lower()))
        tokens |= set(re.findall(r"\btram\s*(\d+)", user_message.lower()))
        tokens |= set(re.findall(r"\bbus\s*(\d+)", user_message.lower()))
        norm_tokens = {_normalize_route_number(t) for t in tokens if t}

        for vehicle in vehicles:
            label, route = _vehicle_route_info(vehicle, routes_by_id)
            if not label:
                continue
            line = _normalize_route_number(_public_route_line(route) or "")
            if line and any(
                t == line or t == _normalize_route_number(label) or line in t or t in line
                for t in norm_tokens
                if t
            ):
                matched_vehicles.append({
                    "label": label,
                    "line": _public_route_line(route),
                    "latitude": vehicle.get("latitude"),
                    "longitude": vehicle.get("longitude"),
                    "fleet_id": vehicle.get("label"),
                })

    return {
        "configured": bool(TRANZY_API_KEY),
        "updated_at": now_local.isoformat(),
        "updated_at_display": now_local.strftime("%Y-%m-%d %H:%M"),
        "vehicles_error": vehicles_err,
        "routes_error": routes_err,
        "total_vehicles": len(vehicles),
        **aggregated,
        "matched_vehicles": matched_vehicles[:8],
    }


def format_live_context_for_prompt(user_message: str | None = None, route_details: list | None = None) -> str:
    snap = build_live_snapshot(user_message)
    if not snap["configured"]:
        return (
            "\nLIVE TRANSPORT DATA:\n"
            "Real-time vehicle positions are not loaded. Add TRANZY_API_KEY to .env "
            "(free key: https://tranzy.dev/accounts — CTP Iași Open Data).\n"
            "Until then, use static route data from transport_data.json and official timetables at www.sctpiasi.ro.\n"
        )

    if snap["vehicles_error"]:
        return (
            f"\nLIVE TRANSPORT DATA (unavailable at {snap['updated_at_display']}):\n"
            f"Could not fetch live vehicles: {snap['vehicles_error']}\n"
            "Fall back to static route information and advise checking www.sctpiasi.ro for live map.\n"
        )

    lines = [
        "",
        iasi_time_context_block(),
        "",
        "LIVE TRANSPORT DATA (CTP Iași / Tranzy Open Data):",
        "IMPORTANT: List only CTP line numbers from route_short_name (e.g. Tram 1, Tram 3, Bus 20, Bus 41). "
        "Never use vehicle fleet IDs (internal numbers like 101, 104, 1031) as route numbers.",
        f"Snapshot time (Iași): {snap['updated_at_display']}",
        f"GPS vehicles tracked: {snap['total_vehicles']}",
        (
            f"CTP lines with at least one GPS vehicle right now: {snap['routes_in_service']} "
            "(NOT the total scheduled tram/bus routes in the network — never use this number when "
            "the user asks how many routes exist in total; use NETWORK SIZE from transport_data.json)."
        ),
    ]

    if snap.get("unassigned_vehicles"):
        lines.append(
            f"Vehicles without a matched route in the feed: {snap['unassigned_vehicles']} "
            "(do not guess their line number)."
        )

    if snap["tram_routes_active"]:
        lines.append("Tram lines active now: " + "; ".join(snap["tram_routes_active"]))
    else:
        lines.append("Tram lines active now: none reported in the latest feed")

    if snap["bus_routes_active"]:
        lines.append("Bus lines active now: " + "; ".join(snap["bus_routes_active"]))
    else:
        lines.append("Bus lines active now: none reported in the latest feed")

    if snap.get("trolley_routes_active"):
        lines.append("Trolley lines active now: " + "; ".join(snap["trolley_routes_active"]))

    if snap["matched_vehicles"]:
        lines.append("Lines matching the user's question (live GPS):")
        for v in snap["matched_vehicles"]:
            parts = [v["label"]]
            lat, lng = v.get("latitude"), v.get("longitude")
            if lat is not None and lng is not None:
                parts.append(f"position {lat},{lng}")
            lines.append("- " + ", ".join(parts))

    lines.append(
        "When the user asks which routes/lines are active: quote ONLY the tram and bus lines listed above "
        "(e.g. Tram 1, Tram 3, Bus 20). Do not invent or extrapolate. Do not list fleet/internal IDs (101, 104, 1031, etc.). "
        "For timetables and stops, use transport_data.json and www.sctpiasi.ro."
    )

    if route_details:
        try:
            from transport_gtfs import format_route_details_for_prompt
            lines.append(format_route_details_for_prompt(route_details))
        except ImportError:
            pass

    return "\n".join(lines) + "\n"


def get_realtime_api_payload() -> dict:
    snap = build_live_snapshot()
    return {
        "configured": snap["configured"],
        "updated_at": snap["updated_at"],
        "total_vehicles": snap["total_vehicles"],
        "routes_in_service": snap["routes_in_service"],
        "unassigned_vehicles": snap.get("unassigned_vehicles", 0),
        "tram_routes_active": snap["tram_routes_active"],
        "bus_routes_active": snap["bus_routes_active"],
        "trolley_routes_active": snap.get("trolley_routes_active", []),
        "error": snap["vehicles_error"] or snap["routes_error"],
    }
