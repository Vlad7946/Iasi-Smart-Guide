export class RoomItem extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("room-item-template");
        const clone = template.content.cloneNode(true);
        const id = this.getAttribute("id");
        const name = this.getAttribute("name");
        const type = this.getAttribute("type");
        const floor = this.getAttribute("floor");
        const image = this.getAttribute("image");
        
        clone.querySelector(".room-name").textContent = name || "";
        clone.querySelector(".room-type").textContent = type || "";
        
        // Convert floor number to label
        let floorLabel = "";
        if (floor !== null && floor !== undefined && floor !== "undefined") {
            const floorNum = parseInt(floor);
            if (floorNum === 0) floorLabel = "Ground Floor";
            else if (floorNum === 1) floorLabel = "First Floor";
            else if (floorNum === 2) floorLabel = "Second Floor";
            else if (floorNum === 3) floorLabel = "Third Floor";
            else floorLabel = `Floor ${floor}`;
        }
        clone.querySelector(".room-floor-info").textContent = floorLabel;
        
        // Set image if available
        if (image) {
            const roomItem = clone.querySelector(".room-item");
            if (roomItem) {
                roomItem.style.backgroundImage = `linear-gradient(rgba(255,255,255,0.5), rgba(255,255,255,0.85)), url('/static/images/${image}')`;
            }
        }
        
        this.innerHTML = "";
        this.addEventListener("click", () => {
            this.dispatchEvent(new CustomEvent("room-selected", {
                detail: this.getAttribute("id"),
                bubbles: true
            }));
        });
        this.appendChild(clone);
    }
}
customElements.define("room-item", RoomItem);