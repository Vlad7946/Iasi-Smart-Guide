/**
 * Palace of Culture - Main Application Logic
 */
//IMPORTAM WEBCOMPONENTSURILE
import {
    loadPalaceData,
    getRoomById,
    loadTransportData,
    loadExhibitionsData
} from './data.js';
import '/static/js/components/banner/Banner.js';
import '/static/js/components/banner/ReloadButton.js';
import '/static/js/components/banner/ToggleMenuButton.js';
import '/static/js/components/MainMenu.js';
import '/static/js/components/BackToMenuButton.js';
import '/static/js/components/TransportGuide.js';
import '/static/js/components/ExhibitionsGuide.js';
import '/static/js/components/sidebar/Sidebar.js';
import '/static/js/components/sidebar/RouteItem.js';
import '/static/js/components/sidebar/TransportSidebar.js';
import '/static/js/components/sidebar/TransportSidebarSearch.js';
import '/static/js/components/sidebar/ExhibitionsSidebar.js';
import '/static/js/components/sidebar/ExhibitionsSidebarSearch.js';
import '/static/js/components/sidebar/ExhibitionItem.js';
import '/static/js/components/chatarea/ChatArea.js';
import '/static/js/components/chatarea/DefaultMessage.js';
import '/static/js/components/chatarea/UserMessage.js';
import '/static/js/components/chatarea/AssistantMessage.js';
import '/static/js/components/chatarea/MessageFactory.js'
import '/static/js/components/chatarea/ChatInput.js';
import '/static/js/components/sidebar/SidebarSearch.js';
import '/static/js/components/sidebar/SidebarFilter.js';
import '/static/js/components/sidebar/RoomItem.js';
import '/static/js/components/sidebar/CloseSidebarButton.js';
import '/static/js/util/open_close_sidebar.js';
import '/static/js/components/ProfilePage.js';
import '/static/js/components/AuthPage.js';
import { getProfileForApi, loadProfile, hasProfileInterests } from './profile.js';
import { fetchRecommendations } from './recommendations.js';
import { fetchSession, canAccessApp, logout, isAuthenticated, getCurrentUser } from './auth.js';

// Navigation state
let currentSection = 'main-menu';

// Navigation function
function navigateToSection(section) {
    const views = document.querySelectorAll('.app-view');
    views.forEach(view => view.classList.add('hidden'));

    switch(section) {
        case 'palace-guide':
            document.getElementById('palaceGuideView').classList.remove('hidden');
            currentSection = 'palace-guide';
            break;
        case 'transport-guide':
            document.getElementById('transportGuideView').classList.remove('hidden');
            currentSection = 'transport-guide';
            break;
        case 'exhibitions-guide':
            document.getElementById('exhibitionsGuideView').classList.remove('hidden');
            currentSection = 'exhibitions-guide';
            break;
        case 'profile':
            document.getElementById('profileView').classList.remove('hidden');
            currentSection = 'profile';
            break;
        case 'auth':
            document.getElementById('authView').classList.remove('hidden');
            currentSection = 'auth';
            break;
        default:
            document.getElementById('mainMenuView').classList.remove('hidden');
            currentSection = 'main-menu';
    }
    updateMenuAuthUI();
}

function updateMenuAuthUI() {
    const logoutBtn = document.getElementById('menuLogoutBtn');
    if (!logoutBtn) return;
    logoutBtn.classList.toggle('hidden', !isAuthenticated());
}

/**
 * Find which chat surface fired the event (palace / transport / exhibitions).
 * Uses the event path so voice + submit work even if currentSection is wrong.
 */
function resolveGuideForChat() {
    if (currentSection === "transport-guide") return "transport";
    if (currentSection === "exhibitions-guide") return "exhibitions";
    return "palace";
}

/** Parse tram/bus lines from user text and fetch live route cards from the API. */
async function fetchTransportRouteCards(message) {
    const queries = [];
    const seen = new Set();
    const add = (line, kind) => {
        const key = `${kind}:${line.toLowerCase()}`;
        if (seen.has(key)) return;
        seen.add(key);
        queries.push({ line, kind });
    };

    for (const m of message.matchAll(/\btram(?:vai|ul)?\s*(\d+[a-z*]?)/gi)) {
        add(m[1], "tram");
    }
    for (const m of message.matchAll(/\bbus(?:ul)?\s*(\d+[a-z*]?)/gi)) {
        add(m[1], "bus");
    }

    const cards = [];
    for (const q of queries.slice(0, 2)) {
        try {
            const params = new URLSearchParams({ line: q.line, kind: q.kind });
            const res = await fetch(`/api/transport-route-detail?${params}`);
            if (res.ok) cards.push(await res.json());
        } catch (err) {
            console.warn("Route detail fetch failed", q, err);
        }
    }
    return cards;
}

function getTransportChatHost(chatFromEvent) {
    if (chatFromEvent?.tagName === "TRANSPORT-GUIDE") return chatFromEvent;
    if (currentSection === "transport-guide") {
        return document.querySelector("transport-guide");
    }
    return null;
}

function resolveChatHostFromSubmitEvent(e) {
    const path = typeof e.composedPath === "function" ? e.composedPath() : [];
    for (const el of path) {
        if (!el || el.nodeType !== Node.ELEMENT_NODE) continue;
        const tag = el.tagName;
        if (tag === "TRANSPORT-GUIDE" || tag === "EXHIBITIONS-GUIDE" || tag === "CHAT-AREA") {
            return el;
        }
    }
    return null;
}

let conversation = [];
let isLoading = false;
let currentRoom = null;
console.log("MAIN LOADED")


// INITIALIZATION
let palaceData = null;
let allRooms = [];
let transportData = null;
let allRoutes = [];
let exhibitionsData = null;
let allExhibitions = [];
// i dont put all the event listeners in a setupeventlisteners() function
// for now. because it is better to have them visible here at the moment
// to get a better idea about application structure
document.addEventListener('DOMContentLoaded', async () => {
    console.log('Initializing Palace app...');
    const result = await loadPalaceData();
    if (!result) return;
    palaceData = result.palaceData;
    // Expose to UI web components that don't have access to this module scope.
    window.palaceData = palaceData;
    allRooms = result.allRooms;
    const sidebar = document.querySelector("sidebar-element");
    if (sidebar) {
        sidebar.setRooms(allRooms);
    }

    // Load transport data
    console.log('Loading transport data...');
    const transportResult = await loadTransportData();
    if (transportResult) {
        transportData = transportResult.transportData;
        allRoutes = transportResult.allRoutes;
        const transportSidebar = document.querySelector("transport-sidebar-element");
        if (transportSidebar) {
            transportSidebar.setRoutes(allRoutes);
        }
        console.log('✓ Transport data loaded:', allRoutes.length, 'routes');
    }

    // Load exhibitions data
    console.log('Loading exhibitions data...');
    const exhibitionsResult = await loadExhibitionsData();
    if (exhibitionsResult) {
        exhibitionsData = exhibitionsResult.exhibitionsData;
        allExhibitions = exhibitionsResult.allExhibitions;
        const exhibitionsSidebar = document.querySelector("exhibitions-sidebar-element");
        if (exhibitionsSidebar) {
            exhibitionsSidebar.setExhibitions(allExhibitions);
        }
        console.log('✓ Exhibitions data loaded:', allExhibitions.length, 'items');
    }

    console.log('App ready!');

    await fetchSession();
    if (canAccessApp()) {
        navigateToSection('main-menu');
    } else {
        navigateToSection('auth');
    }
});

document.addEventListener('auth-changed', () => {
    updateMenuAuthUI();
});

// Navigation event listener
document.addEventListener('navigate', async (e) => {
    const section = e.detail?.section;
    if (section && section !== 'auth' && section !== 'profile' && !canAccessApp()) {
        navigateToSection('auth');
        return;
    }
    if (section) {
        if (section === 'palace-guide' && palaceData) {
            // Set guide context on backend
            await fetch('/set-guide', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ guide: 'palace' })
            });
            // Initialize palace guide if needed
        } else if (section === 'transport-guide') {
            await fetch('/set-guide', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ guide: 'transport' })
            });
        } else if (section === 'exhibitions-guide') {
            await fetch('/set-guide', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ guide: 'exhibitions' })
            });
        }
        navigateToSection(section);
    }
});

document.addEventListener('profile-updated', async () => {
    if (!hasProfileInterests()) return;
    const profile = loadProfile();
    const recs = await fetchRecommendations(profile, allRooms, allExhibitions);
    window.lastRecommendations = recs;
});

document.addEventListener("reset-clicked", () => {
    let chat = null;
    if (currentSection === 'transport-guide') {
        chat = document.querySelector("transport-guide");
    } else if (currentSection === 'exhibitions-guide') {
        chat = document.querySelector("exhibitions-guide");
    } else {
        chat = document.querySelector("chat-area");
    }
    chat?.reset();
    conversation = [];
    showToast('Chat reset', 'info');
});

document.addEventListener("chat-submit", async (e) => {
    if (isLoading) return;
    const message = (typeof e.detail === "string" ? e.detail : "").trim();
    if (!message) return;

    let chat = resolveChatHostFromSubmitEvent(e);
    if (!chat) {
        if (currentSection === "transport-guide") {
            chat = document.querySelector("transport-guide");
        } else if (currentSection === "exhibitions-guide") {
            chat = document.querySelector("exhibitions-guide");
        } else {
            chat = document.querySelector("chat-area");
        }
    }

    if (!chat) {
        console.error("Chat element not found");
        return;
    }

    const onTransport =
        chat?.tagName === "TRANSPORT-GUIDE" || currentSection === "transport-guide";
    const transportHost = onTransport
        ? chat?.tagName === "TRANSPORT-GUIDE"
            ? chat
            : document.querySelector("transport-guide")
        : null;

    const lineQuery =
        onTransport && typeof window.extractTransportLineQuery === "function"
            ? window.extractTransportLineQuery(message)
            : null;

    isLoading = true;
    conversation.push({ role: "user", content: message });
    chat.addMessage("user", message);

    if (lineQuery && typeof window.loadTranzyLine === "function") {
        try {
            await window.loadTranzyLine(lineQuery);
        } catch (err) {
            console.error(err);
            transportHost?.addMessage?.(
                "assistant",
                "Nu am putut încărca datele live pentru această linie."
            );
        } finally {
            isLoading = false;
        }
        return;
    }

    const guide = onTransport ? "transport" : resolveGuideForChat();
    try {
        const payload = { message, guide };
        const profile = getProfileForApi();
        if (profile) payload.profile = profile;

        const res = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await res.json();

        const reply = (data.response || "").trim();
        const host = transportHost && onTransport ? transportHost : chat;
        if (reply) {
            conversation.push({ role: "assistant", content: reply });
            host.addMessage("assistant", reply);
        }

        if (data.live_cards_html || (data.route_details && data.route_details.length)) {
            document.dispatchEvent(
                new CustomEvent("chat-response", {
                    detail: {
                        live_cards_html: data.live_cards_html || "",
                        route_details: data.route_details || [],
                        guide: data.guide,
                    },
                })
            );
        }
    } catch (err) {
        console.error(err);
        (transportHost && onTransport ? transportHost : chat).addMessage("assistant", "Error");
    } finally {
        isLoading = false;
    }
});

// ROOM MANAGEMENT / FUNCTII MUSEUM DATA / FUNCTII CARE POT FI UTILE IN VIITOR
function buildRoomInfoMessage(room) {
    const safeName = escapeHtml(room.name || 'Unknown Room');
    const safeType = escapeHtml(formatType(room.type || 'room'));
    const safeDescription = escapeHtml(room.description || 'No description available');
    const floorLabel = getFloorLabel(room);

    let html = `
        <div style="line-height: 1.42; color: #2c3e50; font-size: 0.85rem;">
            <div style="font-weight: 700; color: #1a2332; font-size: 0.95rem; margin-bottom: 0.25rem;">
                ${safeName}
            </div>
            <div style="display: flex; gap: 0.3rem; flex-wrap: wrap; margin-bottom: 0.3rem;">
                <span style="background: rgba(184, 134, 11, 0.12); color: #7a5a05; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${safeType}</span>
                ${floorLabel ? `<span style="background: #eef1f5; color: #46576b; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${escapeHtml(floorLabel)}</span>` : ''}
            </div>
    `;

    html += `
            <div style="margin-bottom: 0.35rem; color: #394b5a; font-size: 0.82rem; line-height: 1.35;">${safeDescription}</div>
    `;

    if (room.highlights && room.highlights.length > 0) {
        html += `
            <div style="margin-bottom: 0.3rem; font-size: 0.82rem;"><strong>Highlights:</strong></div>
            <ul style="margin: 0 0 0.35rem 1rem; padding: 0; color: #394b5a; font-size: 0.81rem;">
                ${room.highlights.map(item => `<li style="margin-bottom: 0.08rem;">${escapeHtml(item)}</li>`).join('')}
            </ul>
        `;
    }

    const infoRows = [];
    if (room.wing) infoRows.push(`<div><strong>Wing:</strong> ${escapeHtml(room.wing)}</div>`);
    if (room.capacity) infoRows.push(`<div><strong>Capacity:</strong> ${escapeHtml(String(room.capacity))} people</div>`);
    if (room.accessibility) infoRows.push(`<div><strong>Accessibility:</strong> ${escapeHtml(room.accessibility.replace(/_/g, ' '))}</div>`);
    if (room.floor_spanning && Array.isArray(room.floor_spanning)) {
        infoRows.push(`<div><strong>Floors:</strong> ${escapeHtml(room.floor_spanning.map(f => getFloorName(f)).join(', '))}</div>`);
    }

    const museumData = getMuseumDataForRoom(room);
    if (museumData) {
        if (museumData.founded) infoRows.push(`<div><strong>Founded:</strong> ${escapeHtml(String(museumData.founded))}</div>`);
        if (museumData.objects) infoRows.push(`<div><strong>Collection Size:</strong> ${escapeHtml(String(museumData.objects))} objects</div>`);
        if (museumData.artworks) infoRows.push(`<div><strong>Collection Size:</strong> ${escapeHtml(String(museumData.artworks))} artworks</div>`);
        if (museumData.location) infoRows.push(`<div><strong>Museum Location:</strong> ${escapeHtml(museumData.location)}</div>`);
    }

    if (infoRows.length > 0) {
        html += `
            <div style="padding-top: 0.3rem; border-top: 1px solid #e3e8ee; color: #394b5a; display: grid; gap: 0.1rem; margin-bottom: 0.3rem; font-size: 0.82rem;">
                ${infoRows.join('')}
            </div>
        `;
    }

    if (museumData && Array.isArray(museumData.sections) && museumData.sections.length > 0) {
        html += `
            <div style="margin-bottom: 0.28rem; font-size: 0.82rem;"><strong>Sections:</strong></div>
            <ul style="margin: 0 0 0.35rem 1rem; padding: 0; color: #394b5a; font-size: 0.81rem;">
                ${museumData.sections.slice(0, 6).map(section => `<li style="margin-bottom: 0.08rem;">${escapeHtml(section)}</li>`).join('')}
            </ul>
        `;
    }

    html += `<div style="margin-top: 0.2rem; color: #5f6f7f; font-size: 0.76rem;">You can ask me detailed questions about this place.</div></div>`;

    return html;
}

function getMuseumDataForRoom(room) {
    if (!palaceData || !palaceData.palace_info || !palaceData.palace_info.museums || !Array.isArray(palaceData.palace_info.museums.roomsSlot)) {
        return null;
    }

    const museums = palaceData.palace_info.museums.roomsSlot;
    const roomName = normalizeText(room.name || '');
    const roomId = normalizeText(room.id || '');

    const byIdMap = {
        history_museum: 'Moldavia\'s History Museum',
        stefan_procopiu: 'Ștefan Procopiu Science and Technique Museum',
        art_museum: 'Art Museum',
        ethnographic_museum_1: 'Ethnographic Museum of Moldavia',
        ethnographic_museum_2: 'Ethnographic Museum of Moldavia'
    };

    const mappedName = byIdMap[room.id];
    if (mappedName) {
        const mapped = museums.find(museum => normalizeText(museum.name || '') === normalizeText(mappedName));
        if (mapped) return mapped;
    }

    return museums.find(museum => {
        const museumName = normalizeText(museum.name || '');
        return roomName.includes(museumName) || museumName.includes(roomName) || roomId.includes(museumName);
    }) || null;
}

function normalizeText(text) {
    return text
        .toString()
        .toLowerCase()
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .replace(/[^a-z0-9]+/g, ' ')
        .trim();
}

function getFloorName(floorNum) {
    if (floorNum === 0) return 'Ground floor';
    if (floorNum === 1) return 'First floor';
    if (floorNum === 2) return 'Second floor';
    if (floorNum === 3) return 'Third floor';
    return `Floor ${floorNum}`;
}

function getFloorLabel(room) {
    if (room.floor !== undefined) {
        return getFloorName(room.floor);
    }
    if (room.floor_spanning && Array.isArray(room.floor_spanning) && room.floor_spanning.length > 0) {
        return room.floor_spanning.map(f => getFloorName(f)).join(' - ');
    }
    return '';
}

function formatType(type) {
    if (!type) return 'Room';
    return type
        .split(' ')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

function addMessage(text, role, isHtml = false) {
    const chat = document.querySelector("chat-area");
     if (!chat) {
        console.error("chat-area not found");
        return;
    }
    chat.addMessage(role, text)
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
function showToast(message, type = 'info') {
    let toast  = document.getElementById("toast");
    toast.textContent = message;
    toast.className = `toast show ${type}`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}
const style = document.createElement('style');
style.textContent = `
    @keyframes typing {
        0%, 60%, 100% { opacity: 0.5; }
        30% { opacity: 1; }
    }
`;
document.head.appendChild(style);

function getActiveChatMessagesEl() {
    const view = document.querySelector('.app-view:not(.hidden)');
    return view?.querySelector('.chat-messages') ?? null;
}

window.scrollChatToBottom = function scrollChatToBottom() {
    const container = getActiveChatMessagesEl();
    if (!container) return;
    const scroll = () => {
        container.scrollTop = container.scrollHeight;
    };
    requestAnimationFrame(() => {
        scroll();
        requestAnimationFrame(scroll);
    });
};

function syncAppViewportHeight() {
    const height = window.visualViewport?.height ?? window.innerHeight;
    document.querySelectorAll('.app-view:not(.hidden) .app-container').forEach((el) => {
        el.style.height = `${Math.round(height)}px`;
    });
}

function reflowChatLayout() {
    syncAppViewportHeight();
    const view = document.querySelector('.app-view:not(.hidden)');
    const host = view?.querySelector('chat-area, transport-guide, exhibitions-guide');
    const container = getActiveChatMessagesEl();
    if (!host || !container) return;
    void host.offsetHeight;
    void container.offsetHeight;
    if (typeof window.initTransportRouteMaps === 'function') {
        window.initTransportRouteMaps(container);
    }
}

document.addEventListener(
    'focusout',
    (e) => {
        if (e.target.matches('.message-input')) {
            setTimeout(() => {
                reflowChatLayout();
                window.scrollChatToBottom();
            }, 80);
        } else if (e.target.matches('.search-input')) {
            setTimeout(reflowChatLayout, 80);
        }
    },
    true
);

if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', reflowChatLayout);
}
window.addEventListener('resize', reflowChatLayout);
syncAppViewportHeight();

