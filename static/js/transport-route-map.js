/**
 * Leaflet maps for transport route cards — polyline + stop markers from GTFS.
 */
(function () {
    function normalizeColor(color) {
        if (!color) return "#0d9488";
        var c = String(color).replace("#", "").trim();
        if (/^[0-9a-fA-F]{6}$/.test(c)) return "#" + c;
        return "#0d9488";
    }

    window.initTransportRouteMaps = function (root) {
        if (typeof L === "undefined") return;
        var scope = root || document;
        scope.querySelectorAll(".transport-route-map-leaflet:not([data-map-inited])").forEach(function (el) {
            var raw = el.getAttribute("data-route-map");
            if (!raw) return;
            var data;
            try {
                data = JSON.parse(raw);
            } catch (e) {
                console.warn("Invalid route map data", e);
                return;
            }

            el.dataset.mapInited = "1";
            el.innerHTML = "";

            var map = L.map(el, {
                scrollWheelZoom: true,
                zoomControl: true,
            });

            L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
                maxZoom: 19,
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>',
            }).addTo(map);

            var color = normalizeColor(data.color);
            var bounds = [];

            (data.shapes || []).forEach(function (shape, idx) {
                if (!shape.points || shape.points.length < 2) return;
                var latlngs = shape.points.map(function (p) {
                    return [p[0], p[1]];
                });
                L.polyline(latlngs, {
                    color: color,
                    weight: 5,
                    opacity: 0.9,
                    dashArray: idx > 0 ? "8 6" : null,
                }).addTo(map);
                latlngs.forEach(function (ll) {
                    bounds.push(ll);
                });
            });

            (data.stops || [])
                .sort(function (a, b) {
                    return (a.seq || 0) - (b.seq || 0);
                })
                .forEach(function (stop) {
                    var ll = [stop.lat, stop.lon];
                    bounds.push(ll);
                    var marker = L.circleMarker(ll, {
                        radius: 6,
                        color: "#ffffff",
                        weight: 2,
                        fillColor: color,
                        fillOpacity: 1,
                    }).addTo(map);
                    var tip = (stop.seq ? stop.seq + ". " : "") + (stop.name || "Stop");
                    marker.bindTooltip(tip, { direction: "top", offset: [0, -4] });
                });

            (data.vehicles || []).forEach(function (v) {
                var ll = [v.lat, v.lng];
                bounds.push(ll);
                L.circleMarker(ll, {
                    radius: 8,
                    color: "#14532d",
                    weight: 2,
                    fillColor: "#22c55e",
                    fillOpacity: 0.95,
                })
                    .addTo(map)
                    .bindTooltip(
                        "Live GPS" + (v.fleet_id ? " · " + v.fleet_id : ""),
                        { direction: "top" }
                    );
            });

            if (bounds.length >= 2) {
                map.fitBounds(bounds, { padding: [28, 28] });
            } else if (bounds.length === 1) {
                map.setView(bounds[0], 15);
            } else {
                map.setView([47.1585, 27.6014], 13);
            }

            setTimeout(function () {
                map.invalidateSize();
            }, 80);
            setTimeout(function () {
                map.invalidateSize();
            }, 400);
        });
    };
})();
