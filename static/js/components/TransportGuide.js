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

        const defaultMsgTemplate = document.getElementById("transport-default-message-template");
        if (defaultMsgTemplate && this.messagesSlot) {
            this.messagesSlot.appendChild(defaultMsgTemplate.content.cloneNode(true));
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

    addMessage(type, content, isHtml = false, options = {}) {
        const msg = MessageFactory.createMessage(type, content, isHtml);
        if (!msg) return null;

        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) {
            console.error("messagesSlot not found");
            return null;
        }

        if (type === "user") {
            this.messagesSlot.querySelector(".welcome-banner")?.classList.add("is-collapsed");
        }

        if (options.replaceSelection) {
            this.messagesSlot.querySelectorAll(".message.selection-detail").forEach((el) => el.remove());
            msg.classList.add("selection-detail");
        }

        this.messagesSlot.appendChild(msg);
        this.scrollToBottom();
        return msg;
    }

    reset() {
        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) return;
        this.messagesSlot.innerHTML = "";
        const template = document.getElementById("transport-default-message-template");
        if (template) {
            this.messagesSlot.appendChild(template.content.cloneNode(true));
        }
        this.scrollToBottom();
    }
}

customElements.define("transport-guide", TransportGuide);
