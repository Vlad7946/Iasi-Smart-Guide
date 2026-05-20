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
        const msg = document.createElement("default-message");
        this.messagesSlot.appendChild(msg);
        this.scrollToBottom();
    }

}
customElements.define("chat-area", ChatArea);