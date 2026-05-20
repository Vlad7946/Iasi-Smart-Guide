/**
 * Tranzy — un singur panou (în chat). Apare doar la întrebări despre linie.
 */
(function () {
    function getMessagesSlot() {
        var guide = document.querySelector("#transportGuideView transport-guide");
        if (!guide) return null;
        return guide.querySelector(".messages-slot");
    }

    function extractLineQuery(message) {
        if (!message) return null;
        var m = message.match(/\b(tram|bus|trolley|troley)(?:vai|ul)?\s*(\d+[a-z*]?)/i);
        if (m) return (m[1] + " " + m[2]).toLowerCase();
        return null;
    }

    window.extractTransportLineQuery = extractLineQuery;

    function clearRouteCards() {
        var slot = getMessagesSlot();
        if (!slot) return;
        slot.querySelectorAll(".transport-route-message").forEach(function (el) {
            el.remove();
        });
    }

    function showWelcome() {
        var slot = getMessagesSlot();
        var welcome = slot?.querySelector(".welcome-banner");
        if (welcome) welcome.classList.remove("is-collapsed");
    }

    async function refreshWelcomeLiveStatus() {
        var status = document.getElementById("transportLiveStatus");
        if (!status) return;
        try {
            var res = await fetch("/api/transport-realtime?t=" + Date.now());
            var d = await res.json();
            if (!d.configured) {
                status.textContent = "Live GPS: add TRANZY_API_KEY in .env";
                return;
            }
            if (d.error) {
                status.textContent = "Live GPS error: " + d.error;
                return;
            }
            status.textContent =
                "Live GPS: " + (d.total_vehicles || 0) + " vehicles tracked on the network.";
            status.classList.add("is-live");
        } catch {
            status.textContent = "Could not load live status.";
        }
    }

    window.hideTranzyLive = function () {
        clearRouteCards();
        showWelcome();
    };

    window.injectTranzyLiveCards = function (html) {
        if (!html) return false;
        var slot = getMessagesSlot();
        if (!slot) return false;
        clearRouteCards();
        showWelcome();
        var wrap = document.createElement("div");
        wrap.innerHTML = html;
        while (wrap.firstChild) slot.appendChild(wrap.firstChild);
        if (typeof window.initTransportRouteMaps === "function") {
            window.initTransportRouteMaps(slot);
        }
        if (typeof window.scrollChatToBottom === "function") {
            window.scrollChatToBottom();
        }
        return true;
    };

    async function loadLiveLine(message) {
        var query = extractLineQuery(message) || message;
        if (!query) return false;

        var slot = getMessagesSlot();
        if (!slot) return false;

        clearRouteCards();
        showWelcome();

        var loading = document.createElement("div");
        loading.className = "message assistant-message transport-route-loading";
        loading.innerHTML =
            '<div class="message-content"><p class="transport-preview-loading">' +
            '<i class="fas fa-spinner fa-spin"></i> Se încarcă date Tranzy…</p></div>';
        slot.appendChild(loading);

        try {
            var res = await fetch(
                "/api/transport-live-cards?message=" + encodeURIComponent(query) + "&t=" + Date.now()
            );
            loading.remove();
            var d = await res.json();
            if (d.error) {
                var err = document.createElement("div");
                err.className = "message assistant-message";
                err.innerHTML =
                    '<div class="message-content"><p class="tranzy-panel-error">' + d.error + "</p></div>";
                slot.appendChild(err);
                return false;
            }
            if (d.html) {
                window.injectTranzyLiveCards(d.html);
                return true;
            }
            var nf = document.createElement("div");
            nf.className = "message assistant-message";
            nf.innerHTML =
                '<div class="message-content"><p class="tranzy-panel-error">Linia nu a fost găsită.</p></div>';
            slot.appendChild(nf);
            return false;
        } catch (e) {
            loading.remove();
            return false;
        }
    }

    window.loadTranzyLine = loadLiveLine;

    document.addEventListener("DOMContentLoaded", function () {
        showWelcome();
        refreshWelcomeLiveStatus();
        setInterval(refreshWelcomeLiveStatus, 30000);
    });

    document.addEventListener("navigate", function (e) {
        if (e.detail && e.detail.section === "transport-guide") {
            showWelcome();
            setTimeout(refreshWelcomeLiveStatus, 150);
        }
    });

    document.addEventListener("chat-submit", function (e) {
        var view = document.getElementById("transportGuideView");
        if (!view || view.classList.contains("hidden")) return;
        var msg = (typeof e.detail === "string" ? e.detail : "").trim();
        var query = extractLineQuery(msg);
        if (query) loadLiveLine(query);
    });

    document.addEventListener("chat-response", function (e) {
        var d = e.detail || {};
        if (d.live_cards_html) window.injectTranzyLiveCards(d.live_cards_html);
    });

    document.addEventListener("reset-clicked", function () {
        var view = document.getElementById("transportGuideView");
        if (view && !view.classList.contains("hidden")) window.hideTranzyLive();
    });
})();
