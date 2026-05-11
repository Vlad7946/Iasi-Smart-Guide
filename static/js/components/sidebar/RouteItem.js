export class RouteItem extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("route-item-template");
        const clone = template.content.cloneNode(true);
        const id = this.getAttribute("id");
        const number = this.getAttribute("number");
        const name = this.getAttribute("name");
        const type = this.getAttribute("type");
        
        const cleanNumber = (number || "").replace(/\*/g, "");
        clone.querySelector(".route-number").textContent = cleanNumber;
        clone.querySelector(".route-name").textContent = name || "";
        
        // Format type: "tram" or "bus"
        let typeLabel = type === "tram" ? "🚊 Tram" : "🚌 Bus";
        clone.querySelector(".route-type").textContent = typeLabel;
        
        this.innerHTML = "";
        this.addEventListener("click", () => {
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
