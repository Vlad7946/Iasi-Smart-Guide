export class ExhibitionsSidebar extends HTMLElement {
    connectedCallback() {
        if (this.dataset.mounted === "1") return;
        this.dataset.mounted = "1";

        const template = document.getElementById("exhibitions-sidebar-template");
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

        this.exhibitions = [];
        this.filter = "2026";
        this.search = "";
        this.exhibitionsSlot = this.querySelector(".exhibitions-slot");

        this.addEventListener("search-change", (e) => {
            this.search = e.detail;
            this.update();
        });
        this.addEventListener("filter-change", (e) => {
            this.filter = e.detail;
            this.update();
        });
    }

    setExhibitions(exhibitions) {
        this.exhibitions = exhibitions;
        this.update();
    }

    exhibitionYear(exhibition) {
        if (exhibition.year) return String(exhibition.year);
        return "";
    }

    getFilteredExhibitions() {
        const list = this.exhibitions.filter(
            (exhibition) => this.matchesFilter(exhibition) && this.matchesSearch(exhibition)
        );
        return list.sort((a, b) => {
            const byYear = this.exhibitionYear(b).localeCompare(this.exhibitionYear(a));
            if (byYear !== 0) return byYear;
            return (a.title || "").localeCompare(b.title || "", undefined, { sensitivity: "base" });
        });
    }

    matchesFilter(exhibition) {
        if (!this.filter) return true;
        return this.exhibitionYear(exhibition) === String(this.filter);
    }

    matchesSearch(exhibition) {
        if (!this.search) return true;
        const q = this.search.toLowerCase();
        const haystack = [
            exhibition.title,
            exhibition.museum,
            exhibition.short_description,
            exhibition.description,
            exhibition.category,
            ...(exhibition.interests || []),
            ...(exhibition.topics || []),
            ...(exhibition.tags || []),
        ]
            .filter(Boolean)
            .join(" ")
            .toLowerCase();
        return haystack.includes(q);
    }

    formatStatus(status) {
        if (status === "current") return "Current";
        if (status === "future") return "Future";
        if (status === "past") return "Past";
        return status || "";
    }

    renderExhibitions(exhibitions) {
        this.exhibitionsSlot.innerHTML = "";
        if (!exhibitions.length) {
            const empty = document.createElement("p");
            empty.className = "exhibitions-empty-hint";
            empty.textContent = `No exhibitions listed for ${this.filter}. Try another year or clear search.`;
            this.exhibitionsSlot.appendChild(empty);
            return;
        }

        exhibitions.forEach((exhibition) => {
            const item = document.createElement("exhibition-item");
            item.setAttribute("id", exhibition.id);
            item.setAttribute("title", exhibition.title);
            item.setAttribute("museum", exhibition.museum);
            item.setAttribute("status", exhibition.status || "");
            item.setAttribute("category", exhibition.category || "");
            if (exhibition.image_url) {
                item.setAttribute("image_url", exhibition.image_url);
            }
            this.exhibitionsSlot.appendChild(item);
        });
    }

    update() {
        this.renderExhibitions(this.getFilteredExhibitions());
    }
}

customElements.define("exhibitions-sidebar-element", ExhibitionsSidebar);
