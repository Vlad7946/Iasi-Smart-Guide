import { login, register, setGuestMode } from '../auth.js';

export class AuthPage extends HTMLElement {
    connectedCallback() {
        const tpl = document.getElementById('auth-page-template');
        if (!tpl) return;
        this.appendChild(tpl.content.cloneNode(true));

        this.form = this.querySelector('#authForm');
        this.emailInput = this.querySelector('#authEmail');
        this.passwordInput = this.querySelector('#authPassword');
        this.nameInput = this.querySelector('#authDisplayName');
        this.submitBtn = this.querySelector('#authSubmitBtn');
        this.errorEl = this.querySelector('#authError');
        this.tabs = this.querySelectorAll('.auth-tab');
        this.cardTitle = this.querySelector('#authCardTitle');
        this.cardSubtitle = this.querySelector('#authCardSubtitle');
        this.brandTitle = this.querySelector('#authBrandTitle');
        this.mode = 'login';

        this.tabs.forEach(tab => {
            tab.addEventListener('click', () => this.setMode(tab.dataset.mode));
        });

        this.setMode('login');

        this.form?.addEventListener('submit', (e) => this.handleSubmit(e));
        this.querySelector('.btn-guest')?.addEventListener('click', () => {
            setGuestMode(true);
            this.dispatchEvent(new CustomEvent('navigate', {
                detail: { section: 'main-menu' },
                bubbles: true,
                composed: true
            }));
        });
        this.querySelector('.auth-link-profile')?.addEventListener('click', (e) => {
            e.preventDefault();
            this.dispatchEvent(new CustomEvent('navigate', {
                detail: { section: 'profile' },
                bubbles: true,
                composed: true
            }));
        });
    }

    setMode(mode) {
        this.mode = mode;
        this.tabs.forEach(t => t.classList.toggle('active', t.dataset.mode === mode));
        this.submitBtn.textContent = 'Continue';

        if (mode === 'register') {
            if (this.brandTitle) this.brandTitle.textContent = 'Create your visitor account';
            if (this.cardTitle) this.cardTitle.textContent = 'Register';
            if (this.cardSubtitle) {
                this.cardSubtitle.textContent = 'Use your email and password to get started';
            }
            this.passwordInput?.setAttribute('autocomplete', 'new-password');
        } else {
            if (this.brandTitle) this.brandTitle.textContent = 'Sign in to explore the palace';
            if (this.cardTitle) this.cardTitle.textContent = 'Sign in';
            if (this.cardSubtitle) {
                this.cardSubtitle.textContent = 'Use your email and password to continue';
            }
            this.passwordInput?.setAttribute('autocomplete', 'current-password');
        }

        this.clearError();
    }

    async handleSubmit(e) {
        e.preventDefault();
        this.clearError();
        const email = this.emailInput?.value?.trim();
        const password = this.passwordInput?.value || '';
        const displayName = this.nameInput?.value?.trim() || '';

        if (!email || !password) {
            this.showError('Please enter your email and password.');
            return;
        }
        if (password.length < 6) {
            this.showError('Password must be at least 6 characters.');
            return;
        }

        this.submitBtn.disabled = true;
        this.submitBtn.classList.add('loading');

        try {
            if (this.mode === 'register') {
                await register(email, password, displayName);
            } else {
                await login(email, password, displayName);
            }
            this.dispatchEvent(new CustomEvent('navigate', {
                detail: { section: 'main-menu' },
                bubbles: true,
                composed: true
            }));
        } catch (err) {
            this.showError(err.message || 'Something went wrong. Please try again.');
        } finally {
            this.submitBtn.disabled = false;
            this.submitBtn.classList.remove('loading');
        }
    }

    showError(msg) {
        if (!this.errorEl) return;
        this.errorEl.textContent = msg;
        this.errorEl.classList.add('visible');
    }

    clearError() {
        this.errorEl?.classList.remove('visible');
        if (this.errorEl) this.errorEl.textContent = '';
    }
}

customElements.define('auth-page', AuthPage);
