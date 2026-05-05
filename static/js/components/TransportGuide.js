export class TransportGuide extends HTMLElement {
    connectedCallback() {
        const html = `
            <div class="guide-container">
                <div class="guide-content">
                    <h2>Public Transportation Guide</h2>
                    <p>Transport information coming soon...</p>
                </div>
            </div>
        `;
        this.innerHTML = html;
    }
}

customElements.define("transport-guide", TransportGuide);
