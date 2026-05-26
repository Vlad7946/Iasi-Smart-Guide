"""
GTFS route details from Tranzy Open Data (stops, shapes, live vehicles).
Note: Tranzy stop_times for CTP Iași do not include arrival/departure times —
use schedule_url + operating_hours from transport_data.json for exact departures.
"""

from __future__ import annotations

import html
import json
import math
import os
import re
from collections import defaultdict
from functools import lru_cache

from transport_realtime import (
    IASI_TZ,
    TRANZY_API_KEY,
    _format_public_route_label,
    _get_json,
    _normalize_route_number,
    _public_route_line,
    _route_type_label,
    _vehicle_route_info,
    fetch_live_routes,
    fetch_live_vehicles,
    format_iasi_clock,
    now_iasi,
)

STATIC_CACHE_TTL = int(os.getenv("TRANZY_STATIC_CACHE_TTL", "3600"))
MAX_SHAPE_POINTS = 350
MAX_STOPS_IN_CARD = 40

# Average commercial speed for headway estimate (km/h) when Tranzy has no timetable times
_AVG_SPEED_KMH = {"tram": 20.0, "bus": 18.0, "trolley": 18.0}


def _get_static_json(path: str, cache_key: str) -> tuple[list[dict], str | None]:
    return _get_json(path, cache_key, ttl=STATIC_CACHE_TTL)


def fetch_stops() -> tuple[list[dict], str | None]:
    data, err = _get_static_json("stops", "stops")
    return [s for s in (data or []) if isinstance(s, dict)], err


def fetch_trips() -> tuple[list[dict], str | None]:
    data, err = _get_static_json("trips", "trips")
    return [t for t in (data or []) if isinstance(t, dict)], err


def fetch_stop_times() -> tuple[list[dict], str | None]:
    data, err = _get_static_json("stop_times", "stop_times")
    return [st for st in (data or []) if isinstance(st, dict)], err


def fetch_shapes_raw() -> tuple[list[dict], str | None]:
    data, err = _get_static_json("shapes", "shapes")
    return [p for p in (data or []) if isinstance(p, dict)], err


def _downsample_coords(coords: list[list[float]], limit: int) -> list[list[float]]:
    if len(coords) <= limit:
        return coords
    step = max(1, len(coords) // limit)
    sampled = coords[::step]
    if sampled[-1] != coords[-1]:
        sampled.append(coords[-1])
    return sampled


_shapes_index_cache: dict[str, list[list[float]]] | None = None
_shapes_index_at: float = 0.0


def get_shapes_index() -> dict[str, list[list[float]]]:
    global _shapes_index_cache, _shapes_index_at
    import time

    now = time.time()
    if _shapes_index_cache is not None and (now - _shapes_index_at) < STATIC_CACHE_TTL:
        return _shapes_index_cache

    raw, err = fetch_shapes_raw()
    if err or not raw:
        return _shapes_index_cache or {}

    grouped: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
    for pt in raw:
        sid = str(pt.get("shape_id") or "")
        if not sid:
            continue
        grouped[sid].append((
            int(pt.get("shape_pt_sequence") or 0),
            float(pt.get("shape_pt_lat")),
            float(pt.get("shape_pt_lon")),
        ))

    index: dict[str, list[list[float]]] = {}
    for sid, pts in grouped.items():
        pts.sort(key=lambda x: x[0])
        coords = [[p[1], p[2]] for p in pts]
        index[sid] = _downsample_coords(coords, MAX_SHAPE_POINTS)

    _shapes_index_cache = index
    _shapes_index_at = now
    return index


@lru_cache(maxsize=1)
def _transport_data_lookup() -> dict[str, dict]:
    """Map normalized line -> static info from transport_data.json."""
    path = os.path.join(os.path.dirname(__file__), "transport_data.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        return {}

    lookup: dict[str, dict] = {}
    for kind, key in (("tram", "tram_lines"), ("bus", "bus_lines")):
        for route in data.get(key, []):
            num = str(route.get("number", "")).strip()
            if not num:
                continue
            norm = _normalize_route_number(num)
            lookup[f"{kind}:{norm}"] = {
                "name": route.get("name"),
                "route": route.get("route"),
                "operating_hours": route.get("operating_hours"),
                "frequency": route.get("frequency"),
                "schedule_url": route.get("schedule_url"),
                "start": route.get("start"),
                "end": route.get("end"),
            }
    return lookup


def extract_route_queries(text: str | None, max_routes: int = 2) -> list[dict]:
    if not text:
        return []

    queries: list[dict] = []
    seen: set[str] = set()

    def add(line: str, kind: str | None) -> None:
        norm = _normalize_route_number(line)
        if not norm:
            return
        key = f"{kind or ''}:{norm}"
        if key in seen:
            return
        seen.add(key)
        queries.append({"line": line.strip(), "kind": kind})

    lower = text.lower()
    for m in re.finditer(r"\btram(?:vai|ul)?\s*(\d+[a-z\*]?)\b", lower):
        add(m.group(1), "tram")
    for m in re.finditer(r"\bbus(?:ul)?\s*(\d+[a-z\*]?)\b", lower):
        add(m.group(1), "bus")
    for m in re.finditer(r"\b(trolley|troley)\s*(\d+[a-z\*]?)\b", lower):
        add(m.group(2), "trolley")

    for m in re.finditer(r"\b(?:line|route|ruta|linia)\s*(\d+[a-z\*]?)\b", lower):
        add(m.group(1), None)

    if not queries:
        for m in re.finditer(r"\b(\d+[a-z\*]?)\b", lower):
            add(m.group(1), None)

    return queries[:max_routes]


def _polyline_length_km(coords: list) -> float:
    if len(coords) < 2:
        return 0.0
    total = 0.0
    for i in range(1, len(coords)):
        lat1, lon1 = float(coords[i - 1][0]), float(coords[i - 1][1])
        lat2, lon2 = float(coords[i][0]), float(coords[i][1])
        rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
        dlat = rlat2 - rlat1
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
        total += 2 * 6371.0 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return total


def _circuit_km_for_route(route_id: str, trips: list[dict], shapes_index: dict[str, list]) -> float:
    """Approximate full line circuit length from GTFS shapes (all directions)."""
    leg_lengths: list[float] = []
    for trip in trips:
        if str(trip.get("route_id")) != str(route_id):
            continue
        shape_id = str(trip.get("shape_id") or "")
        shape = shapes_index.get(shape_id) or []
        km = _polyline_length_km(shape)
        if km > 0.2:
            leg_lengths.append(km)
    if not leg_lengths:
        return 0.0
    if len(leg_lengths) == 1:
        return leg_lengths[0] * 2.0
    return sum(leg_lengths)


def estimate_headway_minutes(circuit_km: float, vehicle_count: int, route_type: str) -> int | None:
    if vehicle_count <= 0 or circuit_km <= 0:
        return None
    speed = _AVG_SPEED_KMH.get(route_type, 18.0)
    cycle_minutes = (circuit_km / speed) * 60.0
    headway = cycle_minutes / vehicle_count
    return max(2, min(90, round(headway)))


def build_frequency_info(
    route_id: str,
    route_type: str,
    vehicle_count: int,
    catalog_frequency: str | None = None,
    *,
    circuit_km: float | None = None,
    trips: list[dict] | None = None,
    shapes_index: dict[str, list] | None = None,
) -> dict:
    """
    Realistic headway from Tranzy live GPS + GTFS shape length.
    Tranzy stop_times for CTP have no arrival/departure times, so we estimate:
    headway ≈ (circuit time) / (vehicles on line now).
    """
    if circuit_km is None and trips is not None and shapes_index is not None:
        circuit_km = _circuit_km_for_route(route_id, trips, shapes_index)

    minutes = estimate_headway_minutes(float(circuit_km or 0), vehicle_count, route_type)
    if minutes is not None and vehicle_count > 0:
        return {
            "display": f"~{minutes} min (live estimate)",
            "minutes": minutes,
            "source": "live_gps",
            "is_live": True,
        }
    if vehicle_count == 0:
        return {
            "display": "Not running now — see timetable",
            "minutes": None,
            "source": "live_gps",
            "is_live": True,
        }
    if catalog_frequency:
        return {
            "display": catalog_frequency,
            "minutes": None,
            "source": "catalog",
            "is_live": False,
        }
    return {
        "display": "See official timetable",
        "minutes": None,
        "source": "unknown",
        "is_live": False,
    }


def apply_live_frequencies_to_transport_data(data: dict) -> dict:
    """Override static '30 minutes' in transport_data.json with live Tranzy estimates."""
    if not TRANZY_API_KEY:
        return data

    vehicles, _ = fetch_live_vehicles()
    live_routes, _ = fetch_live_routes()
    trips, trips_err = fetch_trips()
    if trips_err or not live_routes:
        return data

    shapes_index = get_shapes_index()
    routes_by_id = {str(r["route_id"]): r for r in live_routes}
    vehicles_per_route: dict[str, int] = defaultdict(int)
    for vehicle in vehicles:
        _, route = _vehicle_route_info(vehicle, routes_by_id)
        if route:
            vehicles_per_route[str(route["route_id"])] += 1

    circuit_cache: dict[str, float] = {}

    def enrich_line(line: dict, kind: str) -> None:
        norm = _normalize_route_number(str(line.get("number", "")))
        if not norm:
            return
        matched = None
        for route in live_routes:
            short = _public_route_line(route)
            if not short or _normalize_route_number(short) != norm:
                continue
            if _route_type_label(route.get("route_type")) != kind:
                continue
            matched = route
            break
        if not matched:
            return
        rid = str(matched["route_id"])
        if rid not in circuit_cache:
            circuit_cache[rid] = _circuit_km_for_route(rid, trips, shapes_index)
        freq = build_frequency_info(
            rid,
            kind,
            vehicles_per_route.get(rid, 0),
            line.get("frequency"),
            circuit_km=circuit_cache[rid],
        )
        line["frequency"] = freq["display"]
        line["frequency_is_live"] = freq["is_live"]
        if freq.get("minutes") is not None:
            line["frequency_minutes"] = freq["minutes"]

    for tram in data.get("tram_lines") or []:
        enrich_line(tram, "tram")
    for bus in data.get("bus_lines") or []:
        enrich_line(bus, "bus")

    return data


def find_route_by_line(line: str, kind_hint: str | None = None) -> dict | None:
    routes, err = fetch_live_routes()
    if err or not routes:
        return None

    target = _normalize_route_number(line)
    matches: list[dict] = []
    for route in routes:
        short = _public_route_line(route)
        if not short or _normalize_route_number(short) != target:
            continue
        if kind_hint:
            if _route_type_label(route.get("route_type")) != kind_hint:
                continue
        matches.append(route)

    if not matches and kind_hint is None:
        for route in routes:
            short = _public_route_line(route)
            if short and _normalize_route_number(short) == target:
                matches.append(route)

    if not matches:
        return None
    return matches[0]


def _build_direction(trip: dict, stops_by_id: dict, stop_times: list[dict], shapes_index: dict) -> dict:
    trip_id = str(trip.get("trip_id"))
    rows = [st for st in stop_times if str(st.get("trip_id")) == trip_id]
    rows.sort(key=lambda x: int(x.get("stop_sequence") or 0))

    stops_all = []
    for row in rows:
        sid = str(row.get("stop_id"))
        stop = stops_by_id.get(sid) or {}
        stops_all.append({
            "stop_id": sid,
            "name": stop.get("stop_name") or f"Stop {sid}",
            "lat": stop.get("stop_lat"),
            "lon": stop.get("stop_lon"),
            "sequence": int(row.get("stop_sequence") or 0),
        })

    stops_out = stops_all[:MAX_STOPS_IN_CARD]

    shape_id = str(trip.get("shape_id") or "")
    shape = shapes_index.get(shape_id, [])

    return {
        "trip_id": trip_id,
        "headsign": trip.get("trip_headsign") or "",
        "direction_id": trip.get("direction_id"),
        "stops": stops_out,
        "stops_all": stops_all,
        "stop_count": len(rows),
        "shape": shape,
    }


def build_route_detail(line: str, kind_hint: str | None = None) -> dict | None:
    if not TRANZY_API_KEY:
        return None

    route = find_route_by_line(line, kind_hint)
    if not route:
        return None

    route_id = str(route.get("route_id"))
    line_name = _public_route_line(route) or line
    kind = _route_type_label(route.get("route_type"))
    label = _format_public_route_label(route) or f"Line {line_name}"

    trips, trips_err = fetch_trips()
    stops, stops_err = fetch_stops()
    stop_times, st_err = fetch_stop_times()
    vehicles, _ = fetch_live_vehicles()
    routes_by_id = {route_id: route}

    if trips_err or stops_err or st_err:
        return {
            "line": line_name,
            "label": label,
            "route_id": route_id,
            "error": trips_err or stops_err or st_err,
        }

    stops_by_id = {str(s.get("stop_id")): s for s in stops if s.get("stop_id") is not None}
    route_trips = [t for t in trips if str(t.get("route_id")) == route_id]
    shapes_index = get_shapes_index()

    directions = [
        _build_direction(t, stops_by_id, stop_times, shapes_index)
        for t in route_trips[:2]
    ]

    live_vehicles = []
    for v in vehicles:
        vlabel, vroute = _vehicle_route_info(v, {route_id: route})
        if not vroute:
            continue
        live_vehicles.append({
            "lat": v.get("latitude"),
            "lng": v.get("longitude"),
            "fleet_id": v.get("label"),
            "label": vlabel,
        })

    static_key = f"{kind}:{_normalize_route_number(line_name)}"
    static_info = dict(_transport_data_lookup().get(static_key, {}))

    frequency = build_frequency_info(
        route_id,
        kind,
        len(live_vehicles),
        static_info.get("frequency"),
        circuit_km=_circuit_km_for_route(route_id, trips, shapes_index),
    )
    static_info["frequency"] = frequency["display"]
    static_info["frequency_is_live"] = frequency["is_live"]
    if frequency.get("minutes") is not None:
        static_info["frequency_minutes"] = frequency["minutes"]

    return {
        "line": line_name,
        "label": label,
        "route_id": route_id,
        "route_long_name": route.get("route_long_name"),
        "route_desc": route.get("route_desc"),
        "route_color": route.get("route_color") or "#00adef",
        "route_type": kind,
        "updated_at": now_iasi().isoformat(),
        "updated_at_display": format_iasi_clock(),
        "directions": directions,
        "live": {
            "vehicle_count": len(live_vehicles),
            "vehicles": live_vehicles[:12],
            "is_active": len(live_vehicles) > 0,
        },
        "static_info": static_info,
        "frequency": frequency,
        "data_sources": {
            "gps": "Tranzy Open Data (CTP Iași)",
            "stops_and_map": "Tranzy GTFS stops/shapes",
            "timetable_times": (
                "Not in Open Data API — use official timetable link below for first/last departure."
            ),
            "schedule_url": static_info.get("schedule_url") or "https://www.sctpiasi.ro",
        },
    }


def build_route_details_for_message(text: str | None, max_routes: int = 2) -> list[dict]:
    details = []
    for q in extract_route_queries(text, max_routes=max_routes):
        detail = build_route_detail(q["line"], q.get("kind"))
        if detail:
            details.append(detail)
    return details


def format_route_details_for_prompt(details: list[dict]) -> str:
    if not details:
        return ""

    lines = ["", "DETAILED LIVE ROUTE DATA (show in UI cards — keep reply short):"]
    for d in details:
        lines.append(f"- {d.get('label')}: {d.get('route_long_name', '')}")
        live = d.get("live") or {}
        lines.append(f"  Live GPS vehicles now: {live.get('vehicle_count', 0)}")
        static = d.get("static_info") or {}
        if static.get("operating_hours"):
            lines.append(f"  Service hours (catalog): {static['operating_hours']}")
        freq = d.get("frequency") or {}
        if freq.get("display"):
            label = "Live estimated headway" if freq.get("is_live") else "Frequency"
            lines.append(f"  {label}: {freq['display']}")
        elif static.get("frequency"):
            lines.append(f"  Frequency: {static['frequency']}")
        ds = d.get("data_sources") or {}
        if ds.get("schedule_url"):
            lines.append(f"  Official timetable: {ds['schedule_url']}")
        for direction in d.get("directions") or []:
            head = direction.get("headsign") or "Direction"
            stop_names = [s["name"] for s in (direction.get("stops") or [])[:12]]
            if stop_names:
                lines.append(f"  {head} stops (Open Data): {', '.join(stop_names)}")
            if direction.get("stop_count", 0) > 12:
                lines.append(f"    … and {direction['stop_count'] - 12} more stops")
    lines.append(
        "A map and full stop list are shown in the chat card. "
        "Do not list every stop in text. Mention live vehicle count and link to official timetable for exact departure times."
    )
    return "\n".join(lines) + "\n"


def _build_map_payload(detail: dict) -> dict:
    """GeoJSON-like payload for Leaflet: route polyline + every stop + live vehicles."""
    color = str(detail.get("route_color") or "0d9488").lstrip("#")
    shapes_out: list[dict] = []
    stops_out: list[dict] = []
    seen_stops: set[str] = set()

    for direction in detail.get("directions") or []:
        points = []
        for pt in direction.get("shape") or []:
            if pt and len(pt) >= 2:
                points.append([float(pt[0]), float(pt[1])])
        if len(points) >= 2:
            shapes_out.append({
                "headsign": direction.get("headsign") or "",
                "points": points,
            })

        for stop in direction.get("stops_all") or direction.get("stops") or []:
            sid = str(stop.get("stop_id") or "")
            if sid and sid in seen_stops:
                continue
            if stop.get("lat") is None or stop.get("lon") is None:
                continue
            if sid:
                seen_stops.add(sid)
            stops_out.append({
                "name": stop.get("name") or "Stop",
                "lat": float(stop["lat"]),
                "lon": float(stop["lon"]),
                "seq": int(stop.get("sequence") or 0),
            })

    vehicles_out = []
    for vehicle in (detail.get("live") or {}).get("vehicles") or []:
        if vehicle.get("lat") is None or vehicle.get("lng") is None:
            continue
        vehicles_out.append({
            "lat": float(vehicle["lat"]),
            "lng": float(vehicle["lng"]),
            "fleet_id": vehicle.get("fleet_id") or "",
        })

    return {
        "color": color,
        "label": detail.get("label") or "",
        "shapes": shapes_out,
        "stops": stops_out,
        "vehicles": vehicles_out,
    }


def _render_frequency_html(detail: dict, static_info: dict) -> str:
    freq = detail.get("frequency") or {}
    text = freq.get("display") or static_info.get("frequency")
    if not text:
        return ""
    label = "Frequency (live estimate)" if freq.get("is_live") else "Frequency"
    return f"<p><strong>{html.escape(label)}:</strong> {html.escape(str(text))}</p>"


def _render_route_map_html(detail: dict) -> str:
    import uuid

    payload = _build_map_payload(detail)
    map_id = f"transport-map-{uuid.uuid4().hex[:10]}"
    data_attr = html.escape(json.dumps(payload, ensure_ascii=False), quote=True)
    return (
        f'<div id="{map_id}" class="transport-route-map-leaflet" '
        f'data-route-map="{data_attr}" role="img" '
        f'aria-label="Hartă traseu {html.escape(str(detail.get("label") or ""))}"></div>'
    )


def _render_one_route_card_html(detail: dict) -> str:
    live = detail.get("live") or {}
    static_info = detail.get("static_info") or {}
    sources = detail.get("data_sources") or {}
    live_class = "is-active" if live.get("is_active") else "is-idle"
    vehicle_count = int(live.get("vehicle_count") or 0)
    vehicle_label = (
        "1 vehicle on live GPS now"
        if vehicle_count == 1
        else f"{vehicle_count} vehicles on live GPS now"
    )

    stops_blocks = []
    for direction in detail.get("directions") or []:
        head = html.escape(str(direction.get("headsign") or "Direction"))
        items = []
        for idx, stop in enumerate((direction.get("stops") or [])[:MAX_STOPS_IN_CARD], start=1):
            name = html.escape(str(stop.get("name") or "Stop"))
            items.append(f'<li><span class="stop-seq">{idx}</span> {name}</li>')
        extra = ""
        total = int(direction.get("stop_count") or len(items))
        if total > len(items):
            extra = f'<p class="transport-card-muted">+ {total - len(items)} more stops</p>'
        list_html = (
            f'<ol class="transport-stop-list">{"".join(items)}</ol>{extra}'
            if items
            else '<p class="transport-card-muted">No stops listed.</p>'
        )
        stops_blocks.append(
            f'<div class="transport-direction">'
            f'<h5 class="transport-direction-title">Towards {head}</h5>{list_html}</div>'
        )

    gps_items = []
    for vehicle in (live.get("vehicles") or [])[:8]:
        if vehicle.get("lat") is None or vehicle.get("lng") is None:
            continue
        fleet = html.escape(str(vehicle.get("fleet_id") or ""))
        fleet_suffix = f" · fleet {fleet}" if fleet else ""
        gps_items.append(
            f"<li>GPS {float(vehicle['lat']):.5f}, {float(vehicle['lng']):.5f}{fleet_suffix}</li>"
        )
    gps_html = (
        f'<ul class="transport-gps-list">{"".join(gps_items)}</ul>'
        if gps_items
        else '<p class="transport-card-muted">No live GPS on this line in the latest feed.</p>'
    )

    schedule_url = html.escape(str(sources.get("schedule_url") or ""))
    map_html = _render_route_map_html(detail)

    return f"""
<div class="message-content transport-route-card">
  <div class="transport-live-badge {live_class}">
    <i class="fas fa-satellite-dish"></i> LIVE · Tranzy Open Data · {html.escape(str(detail.get("updated_at_display") or ""))}
  </div>
  <h4 class="transport-card-title">{html.escape(str(detail.get("label") or "Route"))}</h4>
  <p class="transport-card-route">{html.escape(str(detail.get("route_long_name") or ""))}</p>
  <p class="transport-card-live-count {live_class}"><i class="fas fa-location-dot"></i> {html.escape(vehicle_label)}</p>
  {map_html}
  {gps_html}
  <div class="transport-card-meta">
    {f'<p><strong>Hours:</strong> {html.escape(str(static_info["operating_hours"]))}</p>' if static_info.get("operating_hours") else ""}
    {_render_frequency_html(detail, static_info)}
    {f'<p><a class="transport-schedule-link" href="{schedule_url}" target="_blank" rel="noopener">Official timetable</a></p>' if schedule_url else ""}
  </div>
  <div class="transport-stops-panel"><h5 class="transport-stops-heading">Stops (live GTFS)</h5>{"".join(stops_blocks)}</div>
  <p class="transport-card-source">CTP Iași Open Data · tranzy.ai · OpenStreetMap</p>
</div>"""


def render_route_cards_html(details: list[dict]) -> str:
    """HTML fragment for chat — injected by the browser (no extra JS modules)."""
    if not details:
        return ""
    cards = []
    for detail in details:
        if not detail or detail.get("error"):
            continue
        cards.append(
            '<div class="message assistant-message transport-route-message">'
            + _render_one_route_card_html(detail)
            + "</div>"
        )
    return "".join(cards)


def build_transport_network_summary(data: dict) -> str:
    """Authoritative tram/bus counts and line numbers for prompts and response fixes."""
    trams = data.get("tram_lines") or []
    buses = data.get("bus_lines") or []
    tram_nums = [str(t.get("number", "")).strip() for t in trams if t.get("number")]
    bus_nums = [str(b.get("number", "")).strip() for b in buses if b.get("number")]
    tc, bc = len(tram_nums), len(bus_nums)
    total = tc + bc
    return (
        "CTP IAȘI NETWORK SIZE (authoritative — use these exact counts, never guess):\n"
        f"- {tc} tram routes: {', '.join(tram_nums)}\n"
        f"- {bc} bus routes: {', '.join(bus_nums)}\n"
        f"- {total} scheduled lines in total ({tc} tram + {bc} bus)\n"
        f'When listing the full network, say exactly "{tc} tram routes" and "{bc} bus routes" '
        f'(total {total} lines).\n'
        "GPS vehicles or routes_in_service from live data are NOT the network total.\n"
        "If you list every bus line number, the count in your sentence must match how many you listed.\n"
    )


_NETWORK_SIZE_QUESTION_RE = re.compile(
    r"(?:"
    r"how\s+many\s+(?:routes|lines|buses|trams|tram|bus)"
    r"|(?:routes|lines)\s+in\s+total"
    r"|total\s+(?:number\s+of\s+)?(?:routes|lines)"
    r"|number\s+of\s+(?:routes|lines)"
    r"|câte\s+(?:linii|rute)"
    r")",
    re.IGNORECASE,
)


def is_network_size_question(message: str | None) -> bool:
    return bool(_NETWORK_SIZE_QUESTION_RE.search(message or ""))


_LINE_OVERVIEW_PATTERNS = (
    re.compile(r"\btell\s+me\s+about\b", re.I),
    re.compile(r"\bwhat\s+is\b", re.I),
    re.compile(r"\binfo(?:rmation)?\s+(?:on|about)\b", re.I),
    re.compile(r"\bdescribe\b", re.I),
    re.compile(r"\bdetails?\s+(?:on|about|for)\b", re.I),
    re.compile(
        r"\babout\s+(?:the\s+)?(?:route|line|tram|bus|ruta|linia)\b",
        re.I,
    ),
)

_LINE_PLANNING_HINTS = (
    "how do i",
    "how to get",
    "directions",
    " from ",
    " to ",
    "transfer",
    "closest stop",
    "near ",
    "get to",
    "reach ",
    "plan a trip",
    "navigate",
    "which stop",
)


def is_line_overview_question(
    message: str | None, route_details: list | None = None
) -> bool:
    """True when the user asks about a line and the live route card is enough."""
    if not message or not route_details:
        return False
    if not extract_route_queries(message):
        return False
    lower = message.lower()
    if any(h in lower for h in _LINE_PLANNING_HINTS):
        return False
    if any(p.search(lower) for p in _LINE_OVERVIEW_PATTERNS):
        return True
    return len(lower.split()) <= 10


def build_network_size_answer(
    data: dict,
    *,
    vehicles_tracked: int | None = None,
    local_time: str | None = None,
) -> str:
    """Definitive answer for how many routes/lines exist in the CTP network."""
    tram_count = len(data.get("tram_lines") or [])
    bus_count = len(data.get("bus_lines") or [])
    total = tram_count + bus_count
    text = (
        f"Iasi public transport has {tram_count} tram routes and {bus_count} bus routes, "
        f"for a total of {total} scheduled lines."
    )
    if vehicles_tracked is not None:
        text += (
            f" Tranzy GPS is tracking {vehicles_tracked} vehicles on the road right now; "
            "that is not the same as the number of scheduled routes."
        )
    if local_time:
        text += f" Local time in Iasi is {local_time}."
    return text


def correct_transport_route_counts(text: str, data: dict) -> str:
    """Fix wrong tram/bus route totals the model sometimes invents (e.g. 41 vs 44 buses)."""
    if not text:
        return text
    tram_count = len(data.get("tram_lines") or [])
    bus_count = len(data.get("bus_lines") or [])

    def _fix_count(match: re.Match, correct: int, label: str) -> str:
        found = int(match.group(1))
        if found == correct:
            return match.group(0)
        return f"{correct} {label}"

    result = re.sub(
        r"\b(\d+)\s+tram\s+routes\b",
        lambda m: _fix_count(m, tram_count, "tram routes"),
        text,
        flags=re.IGNORECASE,
    )
    result = re.sub(
        r"\b(\d+)\s+bus\s+routes\b",
        lambda m: _fix_count(m, bus_count, "bus routes"),
        result,
        flags=re.IGNORECASE,
    )
    total_correct = tram_count + bus_count

    def _fix_total(match: re.Match) -> str:
        found = int(match.group(1))
        if found == total_correct:
            return match.group(0)
        return match.group(0).replace(match.group(1), str(total_correct), 1)

    result = re.sub(
        r"(?:for\s+)?a\s+total\s+of\s+(\d+)\s+lines\b",
        _fix_total,
        result,
        flags=re.IGNORECASE,
    )
    result = re.sub(
        r"\b(\d+)\s+lines\s+in\s+total\b",
        lambda m: f"{total_correct} lines in total"
        if int(m.group(1)) != total_correct
        else m.group(0),
        result,
        flags=re.IGNORECASE,
    )
    return result
