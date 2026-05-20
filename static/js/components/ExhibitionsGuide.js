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
        if (!container) return;
        const scroll = () => {
            container.scrollTop = container.scrollHeight;
        };
        requestAnimationFrame(() => {
            scroll();
            requestAnimationFrame(scroll);
        });
    }

    addMessage(type, content, isHtml = false, options = {}) {
        const msg = MessageFactory.createMessage(type, content, isHtml);
        if (!msg) return null;
        if (!this.messagesSlot) {
            this.messagesSlot = this.querySelector(".messages-slot");
        }
        if (!this.messagesSlot) return null;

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
        const template = document.getElementById("exhibitions-default-message-template");
        if (template) {
            this.messagesSlot.appendChild(template.content.cloneNode(true));
        }
        this.scrollToBottom();
    }
}

customElements.define("exhibitions-guide", ExhibitionsGuide);
