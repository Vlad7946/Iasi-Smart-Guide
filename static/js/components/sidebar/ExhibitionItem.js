export class ExhibitionItem extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("exhibition-item-template");
        const clone = template.content.cloneNode(true);

        const title = this.getAttribute("title") || "";
        const museum = this.getAttribute("museum") || "";
        const status = this.getAttribute("status") || "";
        const category = this.getAttribute("category") || "";
        const imageUrl = this.getAttribute("image_url") || "";

        clone.querySelector(".exhibition-title").textContent = title;
        clone.querySelector(".exhibition-museum").textContent = museum;
        clone.querySelector(".exhibition-meta").textContent = `${status} • ${category}`;

        if (imageUrl) {
            const card = clone.querySelector(".exhibition-item");
            const safeImageUrl = encodeURI(imageUrl);
            card.style.backgroundImage = `linear-gradient(rgba(255,255,255,0.5), rgba(255,255,255,0.85)), url('${safeImageUrl}')`;
        }

        this.innerHTML = "";
        this.addEventListener("click", () => {
            this.dispatchEvent(new CustomEvent("exhibition-selected", {
                detail: this.getAttribute("id"),
                bubbles: true,
                composed: true
            }));
        });
        this.appendChild(clone);
    }
}

customElements.define("exhibition-item", ExhibitionItem);
