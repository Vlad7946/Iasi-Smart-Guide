export class MainMenu extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("main-menu-template");
        if (!template) {
            console.error("Main menu template not found");
            return;
        }

        const clone = template.content.cloneNode(true);
        this.appendChild(clone);

        // Event listeners for menu buttons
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
    }
}

customElements.define("main-menu", MainMenu);
