import {open_close_sidebar} from "../../util/open_close_sidebar.js"
export class ToggleMenuButton extends HTMLElement {
    connectedCallback() {
        const template = document.getElementById("toggle-menu-template");
        if (!template) {
            console.error("Toggle menu template missing");
            return;
        }
        const clone = template.content.cloneNode(true);
        this.appendChild(clone);
        const btn = this.querySelector('button');
        const sidebar = document.querySelector("sidebar-element");


        if (btn) {
            btn.addEventListener('click', () => {
                open_close_sidebar();
            });
        }
    }
}

customElements.define("toggle-menu-button", ToggleMenuButton);