import {MessageFactory} from './chatarea/MessageFactory.js'

export class TransportGuide extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("transport-chat-template");
        if (!template) {
            console.error("Transport chat template missing");
            return;
        }
        const clone = template.content.cloneNode(true);
        const originalChildren = Array.from(this.children);
        this.innerHTML = "";
        this.appendChild(clone);
        this.messagesSlot = this.querySelector(".messages-slot");
        this.inputArea = this.querySelector(".input-area");
        
        // Add transport default message
        const defaultMsgTemplate = document.getElementById("transport-default-message-template");
        if (defaultMsgTemplate && this.messagesSlot) {
            const defaultClone = defaultMsgTemplate.content.cloneNode(true);
            this.messagesSlot.appendChild(defaultClone);
        }
        
        originalChildren.forEach(child => {
            if (child.tagName === "CHAT-INPUT"){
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

    addMessage(type, content, isHtml = false){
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
        const template = document.getElementById("transport-default-message-template");
        if (template) {
            const clone = template.content.cloneNode(true);
            this.messagesSlot.appendChild(clone);
        } else {
            const msg = document.createElement("default-message");
            this.messagesSlot.appendChild(msg);
        }
        this.scrollToBottom();
    }

    showInfo() {
        this.addMessage("assistant", `
            <div style="line-height: 1.5; color: #333; font-size: 0.9rem;">
                <div style="margin-bottom: 0.5rem; font-weight: 600; font-size: 1rem; color: #b8860b;">
                    🚌 Public Transportation Iași (CTP Iași)
                </div>
                <div style="margin-bottom: 0.2rem;"><strong>📞 Contact:</strong> 0 800 110 427</div>
                <div style="margin-bottom: 0.2rem;"><strong>🌐 Website:</strong> www.sctpiasi.ro</div>
                <div style="margin-bottom: 0.2rem;"><strong>⏰ Service Update:</strong> Route timetables are currently being updated.</div>
                <div style="margin-bottom: 0.2rem;"><strong>🚊 Network:</strong> Tram lines and bus lines are available in the route list.</div>
                <div style="margin-bottom: 0.2rem;"><strong>💰 Main Fares (lei):</strong></div>
                <div style="margin-left: 1.2rem; margin-bottom: 0.2rem; font-size: 0.85rem;">
                    💵 Urban ticket, 1 ride (120 min): 4.00 lei<br>
                    💵 Urban ticket, 2 rides (2 x 120 min): 8.00 lei<br>
                    🎫 Urban single-user pass, 30 days: 130.00 lei<br>
                    🎫 Urban single-user pass, 7 days: 35.00 lei<br>
                    ⚠️ Penalty fare without valid ticket: 99.00 lei
                </div>
                <div style="margin-top: 0.5rem; padding-top: 0.5rem; border-top: 1px solid #ddd; font-style: italic; color: #666; font-size: 0.85rem;">
                    Ask me in English about any route number. I will keep location names in Romanian.
                </div>
            </div>
        `, true);
    }
}

customElements.define("transport-guide", TransportGuide);
