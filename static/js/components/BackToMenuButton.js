export class BackToMenuButton extends HTMLElement {
    connectedCallback() {
        if (this.querySelector(".back-to-menu-btn")) return;
        const template = document.getElementById("back-to-menu-button-template");
        if (!template) {
            console.error("Back to menu button template not found");
            return;
        }

        const clone = template.content.cloneNode(true);
        const btn = clone.querySelector(".back-to-menu-btn");
        
        if (btn) {
            btn.addEventListener("click", () => {
                this.dispatchEvent(new CustomEvent("navigate", {
                    detail: { section: "main-menu" },
                    bubbles: true,
                    composed: true
                }));
            });
        }

        this.appendChild(clone);
    }
}

customElements.define("back-to-menu-button", BackToMenuButton);
