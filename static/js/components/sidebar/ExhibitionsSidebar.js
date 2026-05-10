export class ExhibitionsSidebar extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("exhibitions-sidebar-template");
        const clone = template.content.cloneNode(true);
        const originalChildren = Array.from(this.children);
        this.innerHTML = "";
        this.appendChild(clone);

        const searchFilterSlot = this.querySelector(".search-filter-slot");
        originalChildren.forEach(child => searchFilterSlot.appendChild(child));

        this.exhibitions = [];
        this.filter = "all";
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

    getFilteredExhibitions() {
        return this.exhibitions.filter((exhibition) => this.matchesFilter(exhibition) && this.matchesSearch(exhibition));
    }

    matchesFilter(exhibition) {
        if (this.filter === "all") return true;
        if (this.filter === "past" || this.filter === "current" || this.filter === "future") {
            return exhibition.status === this.filter;
        }
        return exhibition.category === this.filter;
    }

    matchesSearch(exhibition) {
        if (!this.search) return true;
        const q = this.search.toLowerCase();
        return exhibition.title.toLowerCase().includes(q) ||
            exhibition.museum.toLowerCase().includes(q) ||
            (exhibition.short_description || "").toLowerCase().includes(q);
    }

    renderExhibitions(exhibitions) {
        this.exhibitionsSlot.innerHTML = "";
        exhibitions.forEach((exhibition) => {
            const item = document.createElement("exhibition-item");
            item.setAttribute("id", exhibition.id);
            item.setAttribute("title", exhibition.title);
            item.setAttribute("museum", exhibition.museum);
            item.setAttribute("status", exhibition.status);
            item.setAttribute("category", exhibition.category);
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
