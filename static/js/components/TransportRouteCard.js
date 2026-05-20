/**
 * Live route cards in transport chat — map, stops, GPS (Tranzy Open Data).
 */

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
}

function frequencyLine(detail, staticInfo) {
    const freq = detail?.frequency || {};
    const text = freq.display || staticInfo?.frequency;
    if (!text) return "";
    const label = freq.is_live ? "Frequency (live estimate)" : "Frequency";
    return `<p><strong>${label}:</strong> ${escapeHtml(text)}</p>`;
}

function collectMapPoints(detail) {
    const points = [];
    for (const dir of detail.directions || []) {
        for (const p of dir.shape || []) {
            if (p?.[0] != null && p?.[1] != null) points.push([p[0], p[1]]);
        }
        for (const s of dir.stops || []) {
            if (s.lat != null && s.lon != null) points.push([s.lat, s.lon]);
        }
    }
    for (const v of (detail.live?.vehicles) || []) {
        if (v.lat != null && v.lng != null) points.push([v.lat, v.lng]);
    }
    return points;
}

function buildOsmEmbedUrl(detail) {
    const points = collectMapPoints(detail);
    if (!points.length) {
        return "https://www.openstreetmap.org/export/embed.html?bbox=27.54%2C47.14%2C27.62%2C47.20&layer=mapnik&marker=47.16%2C27.59";
    }
    const lats = points.map((p) => p[0]);
    const lons = points.map((p) => p[1]);
    const pad = 0.008;
    const minLon = Math.min(...lons) - pad;
    const minLat = Math.min(...lats) - pad;
    const maxLon = Math.max(...lons) + pad;
    const maxLat = Math.max(...lats) + pad;
    return (
        `https://www.openstreetmap.org/export/embed.html?bbox=${minLon}%2C${minLat}%2C${maxLon}%2C${maxLat}` +
        "&layer=mapnik"
    );
}

function buildStopsHtml(direction) {
    const stops = direction.stops || [];
    if (!stops.length) {
        return '<p class="transport-card-muted">No stops in Open Data feed.</p>';
    }
    const items = stops
        .map((s, i) => `<li><span class="stop-seq">${i + 1}</span> ${escapeHtml(s.name)}</li>`)
        .join("");
    const more =
        direction.stop_count > stops.length
            ? `<p class="transport-card-muted">+ ${direction.stop_count - stops.length} more stops</p>`
            : "";
    return `<ol class="transport-stop-list">${items}</ol>${more}`;
}

export function renderTransportRouteCard(detail) {
    const card = document.createElement("div");
    card.className = "message assistant-message transport-route-message";

    const live = detail.live || {};
    const staticInfo = detail.static_info || {};
    const sources = detail.data_sources || {};
    const vehicleLabel =
        live.vehicle_count === 1
            ? "1 vehicle on live GPS"
            : `${live.vehicle_count || 0} vehicles on live GPS`;
    const liveClass = live.is_active ? "is-active" : "is-idle";
    const mapUrl = buildOsmEmbedUrl(detail);

    const directionsHtml = (detail.directions || [])
        .map((dir) => {
            const head = escapeHtml(dir.headsign || "Direction");
            return `
                <div class="transport-direction">
                    <h5 class="transport-direction-title">Towards ${head}</h5>
                    ${buildStopsHtml(dir)}
                </div>
            `;
        })
        .join("");

    const vehiclePins = (live.vehicles || [])
        .filter((v) => v.lat != null && v.lng != null)
        .slice(0, 8)
        .map(
            (v) =>
                `<li><i class="fas fa-bus"></i> Live GPS ${v.lat.toFixed(5)}, ${v.lng.toFixed(5)}` +
                `${v.fleet_id ? ` (fleet ${escapeHtml(String(v.fleet_id))})` : ""}</li>`
        )
        .join("");

    card.innerHTML = `
        <div class="message-content transport-route-card">
            <div class="transport-live-badge ${liveClass}">
                <i class="fas fa-satellite-dish"></i>
                LIVE · Tranzy Open Data · ${escapeHtml(detail.updated_at_display || "")}
            </div>
            <h4 class="transport-card-title">${escapeHtml(detail.label || "Route")}</h4>
            <p class="transport-card-route">${escapeHtml(detail.route_long_name || "")}</p>
            <p class="transport-card-live-count ${liveClass}">
                <i class="fas fa-location-dot"></i> ${escapeHtml(vehicleLabel)}
            </p>
            <iframe
                class="transport-route-map"
                title="Route map ${escapeHtml(detail.label || "")}"
                loading="lazy"
                referrerpolicy="no-referrer-when-downgrade"
                src="${mapUrl}"
            ></iframe>
            ${
                vehiclePins
                    ? `<ul class="transport-gps-list">${vehiclePins}</ul>`
                    : '<p class="transport-card-muted">No live GPS vehicles on this line in the latest feed.</p>'
            }
            <div class="transport-card-meta">
                ${
                    staticInfo.operating_hours
                        ? `<p><strong>Service hours:</strong> ${escapeHtml(staticInfo.operating_hours)}</p>`
                        : ""
                }
                ${frequencyLine(detail, staticInfo)}
                <p class="transport-card-muted">${escapeHtml(sources.timetable_times || "")}</p>
                ${
                    sources.schedule_url
                        ? `<p><a class="transport-schedule-link" href="${escapeHtml(sources.schedule_url)}" target="_blank" rel="noopener">Official timetable (first &amp; last departure)</a></p>`
                        : ""
                }
            </div>
            <div class="transport-stops-panel">
                <h5 class="transport-stops-heading">All stops (GTFS)</h5>
                ${directionsHtml}
            </div>
            <p class="transport-card-source">Data: CTP Iași Open Data via tranzy.ai · Map: OpenStreetMap</p>
        </div>
    `;

    return card;
}

export function appendTransportRouteCards(container, details) {
    if (!container || !Array.isArray(details)) return [];
    const added = [];
    for (const detail of details) {
        if (!detail || detail.error) continue;
        const card = renderTransportRouteCard(detail);
        container.appendChild(card);
        added.push(card);
    }
    return added;
}
