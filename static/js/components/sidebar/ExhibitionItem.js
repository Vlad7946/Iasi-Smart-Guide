/** Encode path segments so spaces, apostrophes, etc. work in CSS url(). */
function encodeStaticImageUrl(path) {
    if (!path) return "";
    return path
        .split("/")
        .map((segment, index) => (index === 0 ? segment : encodeURIComponent(segment)))
        .join("/");
}

export class ExhibitionItem extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("exhibition-item-template");
        const clone = template.content.cloneNode(true);

        const title = this.getAttribute("title") || "";
        const museum = this.getAttribute("museum") || "";
        const status = this.getAttribute("status") || "";
        const year = this.getAttribute("year") || "";
        const startDate = this.getAttribute("start_date") || "";
        const endDate = this.getAttribute("end_date") || "";
        const imageUrl = this.getAttribute("image_url") || "";

        const yearEl = clone.querySelector(".exhibition-year");
        if (year && yearEl) {
            yearEl.textContent = year;
        } else if (yearEl) {
            yearEl.hidden = true;
        }

        clone.querySelector(".exhibition-title").textContent = title;
        clone.querySelector(".exhibition-museum").textContent = museum;

        const statusLabel =
            status === "current"
                ? "Current"
                : status === "future"
                  ? "Future"
                  : status === "past"
                    ? "Past"
                    : status;
        const dates =
            startDate && endDate ? `${startDate} – ${endDate}` : startDate || endDate || "";
        clone.querySelector(".exhibition-meta").textContent = dates
            ? `${dates} · ${statusLabel}`
            : statusLabel;

        if (imageUrl) {
            const card = clone.querySelector(".exhibition-item");
            const safeImageUrl = encodeStaticImageUrl(imageUrl);
            card.style.backgroundImage = `url("${safeImageUrl}")`;
        }

        this.innerHTML = "";
        this.appendChild(clone);
    }
}

customElements.define("exhibition-item", ExhibitionItem);
