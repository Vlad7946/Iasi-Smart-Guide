/**
 * Palace of Culture - Main Application Logic
 */
//IMPORTAM WEBCOMPONENTSURILE
import {
    loadPalaceData,
    getRoomById,
    loadTransportData,
    getRouteById,
    loadExhibitionsData,
    getExhibitionById
} from './data.js';
import '/static/js/components/banner/Banner.js';
import '/static/js/components/banner/ReloadButton.js';
import '/static/js/components/banner/InfoButton.js';
import '/static/js/components/banner/ToggleMenuButton.js';
import '/static/js/components/MainMenu.js';
import '/static/js/components/BackToMenuButton.js';
import '/static/js/components/TransportGuide.js';
import '/static/js/components/ExhibitionsGuide.js';
import '/static/js/components/sidebar/Sidebar.js';
import '/static/js/components/sidebar/RouteItem.js';
import '/static/js/components/sidebar/TransportSidebar.js';
import '/static/js/components/sidebar/TransportSidebarSearch.js';
import '/static/js/components/sidebar/TransportSidebarFilter.js';
import '/static/js/components/sidebar/ExhibitionsSidebar.js';
import '/static/js/components/sidebar/ExhibitionsSidebarSearch.js';
import '/static/js/components/sidebar/ExhibitionsSidebarFilter.js';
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
            // Set guide context on backend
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

        const highlightId = e.detail?.highlightId;
        const highlightType = e.detail?.highlightType;
        if (highlightId && highlightType === 'room' && section === 'palace-guide') {
            setTimeout(() => {
                document.dispatchEvent(new CustomEvent('room-selected', { detail: highlightId }));
            }, 300);
        }
        if (highlightId && highlightType === 'exhibition' && section === 'exhibitions-guide') {
            setTimeout(() => {
                document.dispatchEvent(new CustomEvent('exhibition-selected', { detail: highlightId }));
            }, 300);
        }
    }
});

document.addEventListener('profile-updated', async () => {
    if (!hasProfileInterests()) return;
    const profile = loadProfile();
    const recs = await fetchRecommendations(profile, allRooms, allExhibitions);
    window.lastRecommendations = recs;
});

document.addEventListener("room-selected", (e) => {
    const roomId = e.detail;
    const room = getRoomById(roomId);
    if (!room) {
        console.error("Room not found:", roomId);
        return;
    }
    const chat = document.querySelector("chat-area");
    const htmlMessage = buildRoomInfoMessage(room);
    chat.addMessage("assistant", htmlMessage, true);
});

document.addEventListener("route-selected", (e) => {
    const routeId = e.detail;
    const route = getRouteById(routeId);
    if (!route) {
        console.error("Route not found:", routeId);
        return;
    }
    const chat = document.querySelector("transport-guide");
    const htmlMessage = buildRouteInfoMessage(route);
    chat.addMessage("assistant", htmlMessage, true);
});

document.addEventListener("exhibition-selected", (e) => {
    const exhibitionId = e.detail;
    const exhibition = getExhibitionById(exhibitionId);
    if (!exhibition) {
        console.error("Exhibition not found:", exhibitionId);
        return;
    }
    const chat = document.querySelector("exhibitions-guide");
    const htmlMessage = buildExhibitionInfoMessage(exhibition);
    chat.addMessage("assistant", htmlMessage, true);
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

    isLoading = true;
    conversation.push({ role: "user", content: message });
    chat.addMessage("user", message);
    try {
        const payload = { message };
        const profile = getProfileForApi();
        if (profile) payload.profile = profile;

        const res = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        const reply = data.response || "No response";
        conversation.push({ role: "assistant", content: reply });
        chat.addMessage("assistant", data.response || "No response");
    } catch (err) {
        console.error(err);
        chat.addMessage("assistant", "Error");
    } finally {
        isLoading = false;
    }
});

document.addEventListener("info-clicked", () => {
    let chat = null;
    if (currentSection === 'transport-guide') {
        chat = document.querySelector("transport-guide");
    } else if (currentSection === 'exhibitions-guide') {
        chat = document.querySelector("exhibitions-guide");
    } else {
        chat = document.querySelector("chat-area");
    }
    chat?.showInfo();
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

function buildRouteInfoMessage(route) {
    const safeNumber = escapeHtml((route.number || '').replace(/\*/g, ''));
    const safeName = escapeHtml(route.name || 'Unknown Route');
    const typeEmoji = route.type === 'tram' ? '🚊' : '🚌';
    const safeType = route.type === 'tram' ? 'Tram' : 'Bus';
    const safeRoute = escapeHtml(route.route || '');
    const safeStart = escapeHtml(route.start || '');
    const safeEnd = escapeHtml(route.end || '');

    let html = `
        <div style="line-height: 1.42; color: #2c3e50; font-size: 0.85rem;">
            <div style="font-weight: 700; color: #1a2332; font-size: 0.95rem; margin-bottom: 0.25rem;">
                ${typeEmoji} Route ${safeNumber}: ${safeName}
            </div>
            <div style="display: flex; gap: 0.3rem; flex-wrap: wrap; margin-bottom: 0.3rem;">
                <span style="background: rgba(184, 134, 11, 0.12); color: #7a5a05; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${safeType}</span>
                ${route.routeShape === 'circular' ? '<span style="background: #e3f2fd; color: #1976d2; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">Circular</span>' : ''}
            </div>
    `;

    if (safeRoute) {
        html += `<div style="margin-bottom: 0.35rem; color: #394b5a; font-size: 0.82rem; line-height: 1.35;"><strong>Route:</strong> ${safeRoute}</div>`;
    }

    const infoRows = [];
    if (safeStart && safeEnd) infoRows.push(`<div><strong>From:</strong> ${safeStart} <strong>To:</strong> ${safeEnd}</div>`);
    if (route.key_stops && Array.isArray(route.key_stops) && route.key_stops.length > 0) {
        infoRows.push(`<div><strong>Key Stops:</strong> ${escapeHtml(route.key_stops.join(' → '))}</div>`);
    }
    if (route.operating_hours) infoRows.push(`<div><strong>Operating Hours:</strong> ${escapeHtml(route.operating_hours)}</div>`);
    if (route.frequency) infoRows.push(`<div><strong>Frequency:</strong> ${escapeHtml(route.frequency)}</div>`);

    if (infoRows.length > 0) {
        html += `
            <div style="padding-top: 0.3rem; border-top: 1px solid #e3e8ee; color: #394b5a; display: grid; gap: 0.1rem; margin-bottom: 0.3rem; font-size: 0.82rem;">
                ${infoRows.join('')}
            </div>
        `;
    }

    if (route.schedule_url) {
        const safeScheduleUrl = escapeHtml(route.schedule_url);
        html += `
            <div style="margin-top: 0.2rem; margin-bottom: 0.2rem; font-size: 0.8rem;">
                <strong>Official timetable:</strong> <a href="${safeScheduleUrl}" target="_blank" rel="noopener noreferrer">${safeScheduleUrl}</a>
            </div>
        `;
    }

    const mapEmbedUrl = buildRouteMapEmbedUrl(route);
    if (mapEmbedUrl) {
        html += `
            <div style="margin-top: 0.45rem;">
                <div style="font-size: 0.8rem; font-weight: 600; color: #314255; margin-bottom: 0.25rem;">Live map</div>
                <div style="border: 1px solid #d6dde5; border-radius: 10px; overflow: hidden; background: #fff;">
                    <iframe
                        src="${mapEmbedUrl}"
                        title="Live map for route ${safeNumber}"
                        loading="lazy"
                        referrerpolicy="no-referrer-when-downgrade"
                        style="width: 100%; height: 220px; border: 0;"
                        allowfullscreen>
                    </iframe>
                </div>
            </div>
        `;
    }

    html += `<div style="margin-top: 0.2rem; color: #5f6f7f; font-size: 0.76rem;">Ask me for directions to specific destinations using this route!</div></div>`;

    return html;
}

function buildRouteMapEmbedUrl(route) {
    const start = route?.start?.trim();
    const end = route?.end?.trim();

    if (!start && !end) return '';

    const normalizePlace = (place) => `${place}, Iasi, Romania`;
    const encodedStart = start ? encodeURIComponent(normalizePlace(start)) : '';
    const encodedEnd = end ? encodeURIComponent(normalizePlace(end)) : '';

    if (encodedStart && encodedEnd) {
        return `https://maps.google.com/maps?saddr=${encodedStart}&daddr=${encodedEnd}&output=embed`;
    }

    const singlePoint = encodedStart || encodedEnd;
    return `https://maps.google.com/maps?q=${singlePoint}&output=embed`;
}

function buildExhibitionInfoMessage(exhibition) {
    const safeTitle = escapeHtml(exhibition.title || 'Unknown Exhibition');
    const safeMuseum = escapeHtml(exhibition.museum || '');
    const safeCategory = escapeHtml(formatType(exhibition.category || 'general'));
    const safeStatus = escapeHtml(formatType(exhibition.status || 'current'));
    const safeDescription = escapeHtml(exhibition.short_description || 'No description available.');
    const safeLocation = escapeHtml(exhibition.location || 'Palace of Culture, Iasi');
    const safeSource = escapeHtml(exhibition.source_url || '');
    const period = `${formatDate(exhibition.start_date)} - ${formatDate(exhibition.end_date)}`;

    let html = `
        <div style="line-height: 1.42; color: #2c3e50; font-size: 0.85rem;">
            <div style="font-weight: 700; color: #1a2332; font-size: 0.95rem; margin-bottom: 0.25rem;">
                🎨 ${safeTitle}
            </div>
            <div style="display: flex; gap: 0.3rem; flex-wrap: wrap; margin-bottom: 0.3rem;">
                <span style="background: rgba(184, 134, 11, 0.12); color: #7a5a05; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${safeCategory}</span>
                <span style="background: #eef1f5; color: #46576b; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${safeStatus}</span>
                <span style="background: #f4f8ef; color: #44632d; padding: 0.1rem 0.4rem; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">${escapeHtml(period)}</span>
            </div>
            <div style="margin-bottom: 0.35rem; color: #394b5a; font-size: 0.82rem; line-height: 1.35;">${safeDescription}</div>
            <div style="padding-top: 0.3rem; border-top: 1px solid #e3e8ee; color: #394b5a; display: grid; gap: 0.1rem; margin-bottom: 0.35rem; font-size: 0.82rem;">
                <div><strong>Museum:</strong> ${safeMuseum}</div>
                <div><strong>Location:</strong> ${safeLocation}</div>
            </div>
    `;

    if (safeSource) {
        html += `
            <div style="margin-top: 0.2rem; margin-bottom: 0.2rem; font-size: 0.8rem;">
                <strong>Official source:</strong> <a href="${safeSource}" target="_blank" rel="noopener noreferrer">${safeSource}</a>
            </div>
        `;
    }

    html += `<div style="margin-top: 0.2rem; color: #5f6f7f; font-size: 0.76rem;">Ask me what to visit first based on your interests and available time.</div></div>`;
    return html;
}

function formatDate(dateValue) {
    if (!dateValue) return 'N/A';
    const date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) return dateValue;
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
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

