import {MessageFactory} from './chatarea/MessageFactory.js'

export class ExhibitionsGuide extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("exhibitions-chat-template");
        if (!template) {
            console.error("Exhibitions chat template missing");
            return;
        }
        const clone = template.content.cloneNode(true);
        const originalChildren = Array.from(this.children);
        this.innerHTML = "";
        this.appendChild(clone);
        this.messagesSlot = this.querySelector(".messages-slot");

        const defaultMsgTemplate = document.getElementById("exhibitions-default-message-template");
        if (defaultMsgTemplate && this.messagesSlot) {
            this.messagesSlot.appendChild(defaultMsgTemplate.content.cloneNode(true));
        }

        originalChildren.forEach(child => {
            if (child.tagName === "CHAT-INPUT") {
                this.appendChild(child);
            }
        });
    }

    scrollToBottom() {
        const container = this.querySelector(".chat-messages");
        if (container) {
            container.scrollTop = container.scrollHeight;
        }
    }

    addMessage(type, content, isHtml = false) {
        const msg = MessageFactory.createMessage(type, content, isHtml);
        if (!msg) return null;
        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) return;
        this.messagesSlot.appendChild(msg);
        this.scrollToBottom();
    }

    reset() {
        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) return;
        this.messagesSlot.innerHTML = "";
        const template = document.getElementById("exhibitions-default-message-template");
        if (template) {
            this.messagesSlot.appendChild(template.content.cloneNode(true));
        }
        this.scrollToBottom();
    }

    showInfo() {
        this.addMessage("assistant", `
            <div style="line-height: 1.5; color: #333; font-size: 0.9rem;">
                <div style="margin-bottom: 0.5rem; font-weight: 600; font-size: 1rem; color: #b8860b;">
                    🎨 Temporary Exhibitions - Palace of Culture Iași
                </div>
                <div style="margin-bottom: 0.2rem;"><strong>📍 Location:</strong> Palace of Culture, Iași.</div>
                <div style="margin-bottom: 0.2rem;"><strong>🕒 Museum hours:</strong> Tuesday – Sunday, 10:00 – 17:00.</div>
                <div style="margin-bottom: 0.2rem;"><strong>📞 Contact:</strong> +40 232 275 979.</div>
                <div style="margin-bottom: 0.2rem;"><strong>🌐 Exhibitions:</strong> https://palatulculturii.ro/expozitii-palatul-culturii/.</div>
                <div style="margin-top: 0.6rem; padding-top: 0.6rem; border-top: 1px solid #ddd;">
                    <div style="font-weight: 600; font-size: 0.95rem; color: #444; margin-bottom: 0.35rem;">TEMPORARY EXHIBITION TICKETS</div>
                    <div style="font-size: 0.82rem; color: #666; margin-bottom: 0.5rem;">Valid at any museum inside the Palace of Culture.</div>
                    <div style="margin-bottom: 0.4rem;"><strong>Full ticket (ticket office / online)</strong><br>14,00 LEI / 10,00 LEI</div>
                    <div style="margin-bottom: 0.4rem;"><strong>50% reduced ticket (ticket office / online)</strong><br>7,00 LEI / 5,00 LEI</div>
                    <div style="margin-bottom: 0.4rem;"><strong>75% reduced ticket (ticket office / online)</strong><br>3,50 LEI / 2,50 LEI</div>
                    <div style="margin-bottom: 0.15rem;"><strong>Free admission</strong><br>0 LEI</div>
                </div>
                <div style="margin-top: 0.5rem; padding-top: 0.5rem; border-top: 1px solid #ddd; color: #666; font-size: 0.85rem;">
                    Pick an exhibition from the sidebar for details, then ask about past, current, or upcoming shows.
                </div>
            </div>
        `, true);
    }
}

customElements.define("exhibitions-guide", ExhibitionsGuide);
