import { isAuthenticated, logout, setGuestMode, getCurrentUser } from '../auth.js';

export class MainMenu extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("main-menu-template");
        if (!template) {
            console.error("Main menu template not found");
            return;
        }

        const clone = template.content.cloneNode(true);
        this.appendChild(clone);

        this.querySelector(".btn-palace-guide")?.addEventListener("click", () => {
            this.dispatchEvent(new CustomEvent("navigate", {
                detail: { section: "palace-guide" },
                bubbles: true,
                composed: true
            }));
        });

        this.querySelector(".btn-transport-guide")?.addEventListener("click", () => {
            this.dispatchEvent(new CustomEvent("navigate", {
                detail: { section: "transport-guide" },
                bubbles: true,
                composed: true
            }));
        });

        this.querySelector(".btn-exhibitions-guide")?.addEventListener("click", () => {
            this.dispatchEvent(new CustomEvent("navigate", {
                detail: { section: "exhibitions-guide" },
                bubbles: true,
                composed: true
            }));
        });

        this.querySelector(".btn-back-sign-in")?.addEventListener("click", async () => {
            setGuestMode(false);
            if (isAuthenticated()) {
                await logout();
            }
            this.dispatchEvent(new CustomEvent("navigate", {
                detail: { section: "auth" },
                bubbles: true,
                composed: true
            }));
        });

        this.querySelectorAll(".btn-menu-profile").forEach((btn) => {
            btn.addEventListener("click", () => {
                this.dispatchEvent(new CustomEvent("navigate", {
                    detail: { section: "profile" },
                    bubbles: true,
                    composed: true
                }));
            });
        });

        this.querySelector(".btn-menu-logout")?.addEventListener("click", async () => {
            await logout();
            this.dispatchEvent(new CustomEvent("navigate", {
                detail: { section: "auth" },
                bubbles: true,
                composed: true
            }));
        });

        this.updateUserUI();
        document.addEventListener('auth-changed', () => this.updateUserUI());
    }

    updateUserUI() {
        const logoutBtn = this.querySelector('.btn-menu-logout');
        const greeting = this.querySelector('#menuUserGreeting');
        const authed = isAuthenticated();
        const user = getCurrentUser();

        logoutBtn?.classList.toggle('hidden', !authed);

        if (greeting) {
            const name = user?.displayName?.trim();
            if (authed && name) {
                greeting.textContent = `Welcome, ${name}`;
                greeting.classList.remove('hidden');
            } else {
                greeting.textContent = '';
                greeting.classList.add('hidden');
            }
        }
    }
}

customElements.define("main-menu", MainMenu);
