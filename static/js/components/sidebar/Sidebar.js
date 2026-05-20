export class Sidebar extends HTMLElement {
    connectedCallback() {
        if (this.dataset.mounted === "1") return;
        this.dataset.mounted = "1";

        const template = document.getElementById("sidebar-template");
        const clone = template.content.cloneNode(true);
        const originalChildren = Array.from(this.children);
        this.innerHTML = "";
        this.appendChild(clone);

        const searchFilterSlot = this.querySelector(".search-filter-slot");
        const actionsSlot = this.querySelector(".guide-sidebar-actions");

        originalChildren.forEach((child) => {
            if (child.tagName === "CLOSE-SIDEBAR-BUTTON") {
                actionsSlot?.appendChild(child);
            } else {
                searchFilterSlot.appendChild(child);
            }
        });

        actionsSlot?.addEventListener("click", (e) => {
            const btn = e.target.closest("[data-guide-action]");
            if (!btn) return;
            if (btn.dataset.guideAction === "back") {
                this.dispatchEvent(
                    new CustomEvent("navigate", {
                        detail: { section: "main-menu" },
                        bubbles: true,
                        composed: true,
                    })
                );
            } else if (btn.dataset.guideAction === "reset") {
                this.dispatchEvent(new CustomEvent("reset-clicked", { bubbles: true }));
            }
        });

        this.rooms = [];
        this.filter = "all";
        this.search = "";
        this.roomsSlot = this.querySelector(".rooms-slot");

        this.addEventListener("search-change", (e) => {
            this.search = e.detail;
            this.update();
        });
        this.addEventListener("filter-change", (e) => {
            this.filter = e.detail;
            this.update();
        });
    }

    setRooms(rooms) {
        this.rooms = rooms;
        this.update();
    }

    getFilteredRooms() {
        return this.rooms.filter((room) => {
            return this.matchesFilter(room) && this.matchesSearch(room);
        });
    }

    matchesFilter(room) {
        return this.filter === "all" || room.type === this.filter;
    }

    matchesSearch(room) {
        if (!this.search) return true;
        return room.name.toLowerCase().includes(this.search.toLowerCase());
    }

    renderRooms(rooms) {
        this.roomsSlot.innerHTML = "";
        rooms.forEach((room) => {
            const item = document.createElement("room-item");
            item.setAttribute("id", room.id);
            item.setAttribute("name", room.name);
            item.setAttribute("type", room.type);
            item.setAttribute("floor", room.floor);
            if (room.image) {
                item.setAttribute("image", room.image);
            }
            this.roomsSlot.appendChild(item);
        });
    }

    update() {
        const rooms = this.getFilteredRooms();
        this.renderRooms(rooms);
    }
}

customElements.define("sidebar-element", Sidebar);
