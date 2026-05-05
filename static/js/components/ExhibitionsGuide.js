export class ExhibitionsGuide extends HTMLElement {
    connectedCallback() {
        const html = `
            <div class="guide-container">
                <div class="guide-content">
                    <h2>Temporary Exhibitions</h2>
                    <p>Exhibitions information coming soon...</p>
                </div>
            </div>
        `;
        this.innerHTML = html;
    }
}

customElements.define("exhibitions-guide", ExhibitionsGuide);
