const EXHIBITION_YEARS = [];
for (let y = 2026; y >= 2016; y -= 1) {
    EXHIBITION_YEARS.push(String(y));
}

export class ExhibitionsSidebarFilter extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("exhibitions-sidebar-filter-template");
        this.appendChild(template.content.cloneNode(true));

        const slot = this.querySelector(".filter-tab-slot");
        if (!slot) return;

        slot.innerHTML = "";
        const buttons = [];

        EXHIBITION_YEARS.forEach((year, index) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = `filter-tab${index === 0 ? " active" : ""}`;
            btn.setAttribute("data-filter", year);
            btn.textContent = year;
            slot.appendChild(btn);
            buttons.push(btn);
        });

        buttons.forEach((btn) => {
            btn.addEventListener("click", () => {
                buttons.forEach((b) => b.classList.remove("active"));
                btn.classList.add("active");
                this.dispatchEvent(
                    new CustomEvent("filter-change", {
                        detail: btn.getAttribute("data-filter"),
                        bubbles: true,
                    })
                );
            });
        });

        // Default: current year timeline
        this.dispatchEvent(
            new CustomEvent("filter-change", {
                detail: EXHIBITION_YEARS[0],
                bubbles: true,
            })
        );
    }
}

customElements.define("exhibitions-sidebar-filter", ExhibitionsSidebarFilter);
