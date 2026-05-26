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
        m = message.match(/\b(?:line|route|ruta|linia)\s*(\d+[a-z*]?)\b/i);
        if (m) return "route " + m[1].toLowerCase();
        m = message.match(
            /\babout\s+(?:the\s+)?(?:(tram|bus|route|line|ruta|linia)\s+)?(\d+[a-z*]?)\b/i
        );
        if (m) {
            var kind = (m[1] || "route").toLowerCase();
            if (kind === "line" || kind === "ruta" || kind === "linia") kind = "route";
            return kind + " " + m[2].toLowerCase();
        }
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
            '<i class="fas fa-spinner fa-spin"></i> Tranzy data is loading…</p></div>';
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
                '<div class="message-content"><p class="tranzy-panel-error">Linia nu a fost găsită în Tranzy.</p></div>';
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
    });

    document.addEventListener("navigate", function (e) {
        if (e.detail && e.detail.section === "transport-guide") {
            showWelcome();
        }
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
