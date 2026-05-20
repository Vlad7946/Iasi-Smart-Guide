export class TransportSidebar extends HTMLElement {
    connectedCallback() {
        if (this.dataset.mounted === "1") return;
        this.dataset.mounted = "1";

        const template = document.getElementById("transport-sidebar-template");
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

        this.routes = [];
        this.filter = "all";
        this.search = "";
        this.routesSlot = this.querySelector(".routes-slot");

        this.addEventListener("search-change", (e) => {
            this.search = e.detail;
            this.update();
        });
        this.addEventListener("filter-change", (e) => {
            this.filter = e.detail;
            this.update();
        });
    }

    setRoutes(routes) {
        this.routes = routes;
        this.update();
    }

    getFilteredRoutes() {
        return this.routes.filter((route) => {
            return this.matchesFilter(route) && this.matchesSearch(route);
        });
    }

    matchesFilter(route) {
        if (this.filter === "all") return true;
        if (this.filter === "tram") return route.type === "tram";
        if (this.filter === "bus") return route.type === "bus";
        return false;
    }

    matchesSearch(route) {
        if (!this.search) return true;
        const searchLower = this.search.toLowerCase();
        return (
            route.number.toString().includes(searchLower) ||
            route.name.toLowerCase().includes(searchLower) ||
            (route.route && route.route.toLowerCase().includes(searchLower))
        );
    }

    renderRoutes(routes) {
        this.routesSlot.innerHTML = "";
        routes.forEach((route) => {
            const item = document.createElement("route-item");
            item.setAttribute("id", route.id);
            item.setAttribute("number", route.number);
            item.setAttribute("name", route.name);
            item.setAttribute("type", route.type);
            this.routesSlot.appendChild(item);
        });
    }

    update() {
        const routes = this.getFilteredRoutes();
        this.renderRoutes(routes);
    }
}

customElements.define("transport-sidebar-element", TransportSidebar);
