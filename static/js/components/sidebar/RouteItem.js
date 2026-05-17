export class RouteItem extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("route-item-template");
        const clone = template.content.cloneNode(true);
        const number = this.getAttribute("number");
        const name = this.getAttribute("name");
        const type = this.getAttribute("type") || "tram";

        const cleanNumber = (number || "").replace(/\*/g, "");
        const card = clone.querySelector(".route-item");
        card.dataset.type = type;

        clone.querySelector(".route-number").textContent = cleanNumber;
        clone.querySelector(".route-name").textContent = name || "";

        const iconEl = clone.querySelector(".route-type-icon");
        const labelEl = clone.querySelector(".route-type-label");
        if (type === "bus") {
            iconEl.className = "fa-solid fa-bus route-type-icon";
            labelEl.textContent = "Bus";
        } else {
            iconEl.className = "fa-solid fa-train-tram route-type-icon";
            labelEl.textContent = "Tram";
        }

        this.innerHTML = "";
        this.addEventListener("click", () => {
            const slot = this.closest(".routes-slot");
            slot?.querySelectorAll(".route-item").forEach((el) => el.classList.remove("active"));
            this.querySelector(".route-item")?.classList.add("active");

            this.dispatchEvent(new CustomEvent("route-selected", {
                detail: this.getAttribute("id"),
                bubbles: true,
                composed: true
            }));
        });
        this.appendChild(clone);
    }
}

customElements.define("route-item", RouteItem);
