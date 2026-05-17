import {MessageFactory} from './MessageFactory.js'
export class ChatArea extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("chat-template");
        if (!template) {
            console.error("Chat template missing");
            return;
        }
        const clone = template.content.cloneNode(true);
        const originalChildren = Array.from(this.children);
        this.innerHTML = "";
        this.appendChild(clone);
        this.messagesSlot = this.querySelector(".messages-slot");
        this.inputArea = this.querySelector(".input-area");
        originalChildren.forEach(child => {
            if (child.tagName === "CHAT-INPUT"){
                this.appendChild(child);
            } else {
                this.messagesSlot.appendChild(child);
            }
        });


    }
    scrollToBottom() {
        const container = this.querySelector(".chat-messages");
        if (container) {
            container.scrollTop = container.scrollHeight;
        }
    }
    addMessage(type,content, isHtml = false){
        const msg = MessageFactory.createMessage(type, content, isHtml);
        if (!msg) return null;
        else {
            if (!this.messagesSlot) {
                this.messagesSlot = this.querySelector(".messages-slot");
            }
            if (!this.messagesSlot) {
                console.error("messagesSlot not found");
                return;
            }
            this.messagesSlot.appendChild(msg);
            this.scrollToBottom();
        }
    }
    reset() {
        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) return;
        this.messagesSlot.innerHTML = "";
        const msg = document.createElement("default-message");
        this.messagesSlot.appendChild(msg);
        this.scrollToBottom();
    }
    // ugly HTML in JS TODO fix
    showInfo() {
        const palaceData = window.palaceData;
        const ticketing = palaceData?.palace_info?.ticketing;

        // Minimal HTML escaping (values come from our JSON, but this keeps the component safe).
        const escapeHtml = (text) => {
            if (text === undefined || text === null) return '';
            return String(text)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;');
        };

        let ticketingBlock = '';
        if (ticketing) {
            const museums = ticketing.individual_museum_ticket?.applies_to_museums || [];
            const prices = ticketing.individual_museum_ticket?.prices || {};
            const palaceVisit = ticketing.palace_visit_ticket_all_4_museums || {};
            const palaceVisitPrices = palaceVisit.prices || {};
            const clockTowerVisit = ticketing.clock_tower_visit_ticket || {};
            const included = ticketing.included_in_any_museum_ticket || [];
            const hallsTour = ticketing.representative_halls_tour || {};
            const hallsTourGuided = ticketing.representative_halls_tour_guided || {};
            const guidingFee = ticketing.museum_guiding_fee_per_museum_per_group || {};
            const audioGuide = ticketing.audio_guide_rental || {};

            const museumsText = museums.length ? museums.join(', ') : 'the 4 museums';
            const includedText = included.length ? included.join(', ') : 'Honor Hall, Voivodes\' Room, and Henri Coandă Room';

            ticketingBlock = `
                <div style="margin-top: 0.6rem; padding-top: 0.55rem; border-top: 1px solid #ddd;">
                    <div style="margin-bottom: 0.35rem; font-weight: 700; font-size: 1rem; color: #333;">
                        🎟️ Tickets & Prices
                    </div>

                    <div style="margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>Individual museum tickets (each of the 4 museums):</strong> ${escapeHtml(museumsText)}
                    </div>

                    <ul style="margin: 0 0 0.35rem 1rem; padding: 0; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <li><strong>Full ticket (adult):</strong> ${escapeHtml(prices.full_ticket?.box_office)} at the box office / ${escapeHtml(prices.full_ticket?.online)} online</li>
                        <li><strong>Reduced 50%:</strong> ${escapeHtml(prices.reduced_50_percent?.box_office)} / ${escapeHtml(prices.reduced_50_percent?.online)} (box office / online)</li>
                        <li><strong>Reduced 75%:</strong> ${escapeHtml(prices.reduced_75_percent?.box_office)} / ${escapeHtml(prices.reduced_75_percent?.online)} (box office / online)</li>
                        <li><strong>Free ticket:</strong> ${escapeHtml(prices.free_ticket?.box_office || '0 lei')}</li>
                    </ul>

                    <div style="margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>Palace of Culture visit ticket (access to all 4 museums):</strong><br>
                        <span style="font-size: 0.83rem; color: #4b5e70;">${escapeHtml(palaceVisit.description || '')}</span>
                    </div>

                    <ul style="margin: 0 0 0.35rem 1rem; padding: 0; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <li><strong>Full ticket (adult):</strong> ${escapeHtml(palaceVisitPrices.full_ticket?.box_office)} at the box office / ${escapeHtml(palaceVisitPrices.full_ticket?.online)} online</li>
                        <li><strong>Reduced 50%:</strong> ${escapeHtml(palaceVisitPrices.reduced_50_percent?.box_office)} / ${escapeHtml(palaceVisitPrices.reduced_50_percent?.online)} (box office / online)</li>
                        <li><strong>Reduced 75%:</strong> ${escapeHtml(palaceVisitPrices.reduced_75_percent?.box_office)} / ${escapeHtml(palaceVisitPrices.reduced_75_percent?.online)} (box office / online)</li>
                        <li><strong>Free ticket:</strong> ${escapeHtml(palaceVisitPrices.free_ticket?.box_office || '0 lei')}</li>
                    </ul>

                    <div style="margin-top: 0.35rem; margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>${escapeHtml(clockTowerVisit.name || 'Clock Tower visit ticket')}:</strong>
                        ${escapeHtml(clockTowerVisit.prices?.single_price?.box_office || '')} at the box office / ${escapeHtml(clockTowerVisit.prices?.single_price?.online || '')} online
                    </div>

                    <div style="margin-top: 0.35rem; margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>${escapeHtml(hallsTour.name || 'Representative halls tour')}:</strong> ${escapeHtml(hallsTour.prices?.single_price?.online || '')} (online only)
                    </div>
                    <div style="margin-left: 0.1rem; margin-bottom: 0.25rem; color: #4b5e70; font-size: 0.82rem; line-height: 1.35;">
                        ${escapeHtml(hallsTour.availability || '')} ${hallsTour.purchase?.online_note ? ` ${escapeHtml(hallsTour.purchase.online_note)}` : ''}
                    </div>

                    <div style="margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>${escapeHtml(hallsTourGuided.name || 'Guided representative halls tour')}:</strong> ${escapeHtml(hallsTourGuided.prices?.single_price?.online || '')} (online only)
                    </div>
                    <div style="margin-left: 0.1rem; margin-bottom: 0.25rem; color: #4b5e70; font-size: 0.82rem; line-height: 1.35;">
                        ${escapeHtml(hallsTourGuided.schedule || '')} ${hallsTourGuided.purchase?.online_note ? ` ${escapeHtml(hallsTourGuided.purchase.online_note)}` : ''}
                    </div>

                    <div style="margin-top: 0.35rem; margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>Guiding fee (per museum / per group):</strong> ${escapeHtml(guidingFee.prices?.box_office)} at the box office / ${escapeHtml(guidingFee.prices?.online)} online
                    </div>
                    <div style="margin-left: 0.1rem; margin-bottom: 0.25rem; color: #4b5e70; font-size: 0.82rem; line-height: 1.35;">
                        ${escapeHtml(guidingFee.description || '')}
                    </div>

                    <div style="margin-bottom: 0.2rem; color: #394b5a; font-size: 0.85rem; line-height: 1.35;">
                        <strong>Audio guide rental:</strong> ${escapeHtml(audioGuide.price || '')} (languages: ${(audioGuide.languages || []).map(escapeHtml).join(', ')})
                    </div>

                    <div style="margin-top: 0.25rem; color: #394b5a; font-size: 0.82rem; line-height: 1.35;">
                        <strong>Included with any museum ticket:</strong> ${escapeHtml(includedText)}
                    </div>
                </div>
            `;
        }

        this.addMessage("assistant", `
            <div style="line-height: 1.5; color: #333; font-size: 0.9rem;">
                <div style="margin-bottom: 0.5rem; font-weight: 600; font-size: 1rem; color: #b8860b;">
                    🏛️ Palace of Culture (Palatul Culturii)
                </div>
                <div style="margin-bottom: 0.2rem;"><strong>📍 Location:</strong> Boulevard Ștefan cel Mare și Sfânt 1, Iași</div>
                <div style="margin-bottom: 0.2rem;"><strong>🏗️ Construction:</strong> 1906 - 1925</div>
                <div style="margin-bottom: 0.2rem;"><strong>👨‍🏫 Architects:</strong> Ion D. Berindey, Alexandru D. Xenopol, Grigore Cerchez</div>
                <div style="margin-bottom: 0.2rem;"><strong>📏 Height:</strong> 55 meters</div>
                <div style="margin-bottom: 0.2rem;"><strong>🏛️ Architectural Style:</strong> Neo-Gothic & Neoclassical</div>
                <div style="margin-bottom: 0.2rem;"><strong>⏰ Opening Hours:</strong></div>
                <div style="margin-left: 1.2rem; margin-bottom: 0.2rem; font-size: 0.85rem;">
                    📅 Monday & Tuesday: Closed<br>
                    📅 Wednesday - Sunday: 10:00 - 17:00
                </div>
                <div style="margin-bottom: 0.2rem;"><strong>📞 Contact:</strong> +40 232 275 979</div>
                <div style="margin-bottom: 0.2rem;"><strong>🌐 Website:</strong> www.palatulculturii.ro</div>

                ${ticketingBlock}

                <div style="margin-top: 0.5rem; padding-top: 0.5rem; border-top: 1px solid #ddd; font-style: italic; color: #666; font-size: 0.85rem;">
                    This iconic Neo-Gothic building houses multiple museums and cultural institutions dedicated to Moldavian heritage and history.
                </div>
            </div>
        `, true);
    }

}
customElements.define("chat-area", ChatArea);