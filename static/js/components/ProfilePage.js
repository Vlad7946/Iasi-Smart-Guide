import { loadProfile, saveProfile, resetProfile, getProfileCompletion } from '../profile.js';
import { loadInterestsConfig, fetchRecommendations } from '../recommendations.js';
import { loadPalaceData, loadExhibitionsData } from '../data.js';
import { getCurrentUser, isAuthenticated, setGuestMode, canAccessApp } from '../auth.js';

export class ProfilePage extends HTMLElement {
    constructor() {
        super();
        this.config = null;
        this.profile = loadProfile();
        this.allRooms = [];
        this.allExhibitions = [];
    }

    connectedCallback() {
        const template = document.getElementById('profile-page-template');
        if (!template) return;
        this.appendChild(template.content.cloneNode(true));
        this.bindElements();
        this.init();
    }

    bindElements() {
        this.nameInput = this.querySelector('#profileName');
        this.interestsGrid = this.querySelector('#interestsGrid');
        this.durationSelect = this.querySelector('#visitDuration');
        this.saveBtn = this.querySelector('#saveProfileBtn');
        this.resetBtn = this.querySelector('#resetProfileBtn');
        this.resetConfirmBar = this.querySelector('#resetConfirmBar');
        this.resetConfirmOk = this.querySelector('#resetConfirmOk');
        this.resetConfirmCancel = this.querySelector('#resetConfirmCancel');
        this.backBtn = this.querySelector('.btn-back-nav');
        this.continueBtn = this.querySelector('.btn-continue-guides');
        this.recExhibitions = this.querySelector('#recExhibitions');
        this.recRooms = this.querySelector('#recRooms');
        this.emptyRec = this.querySelector('#emptyRecommendations');
        this.recSection = this.querySelector('#recommendationsSection');
        this.completionRing = this.querySelector('#profileCompletionRing');
        this.completionPct = this.querySelector('#profileCompletionPct');
        this.interestSearch = this.querySelector('#interestSearch');
        this.interestSelectedCount = this.querySelector('#interestSelectedCount');
        this.saveBtnMobile = this.querySelector('#saveProfileBtnMobile');
        this.ringCircumference = 326.73;
        this.userNameEl = this.querySelector('#profileUserName');
        this.userEmailEl = this.querySelector('#profileUserEmail');
        this.avatarEl = this.querySelector('#profileAvatarLg');
        this.statInterests = this.querySelector('#statInterests');
        this.statDuration = this.querySelector('#statDuration');
        this.accountBadge = this.querySelector('#profileAccountBadge');
    }

    async init() {
        const [config, palaceResult, exhibitionsResult] = await Promise.all([
            loadInterestsConfig(),
            loadPalaceData(),
            loadExhibitionsData()
        ]);

        this.config = config;
        this.allRooms = palaceResult?.allRooms || [];
        this.allExhibitions = exhibitionsResult?.allExhibitions || [];
        this.profile = loadProfile();

        this.renderUserSidebar();
        this.renderDurationOptions();
        this.renderInterestTiles();
        this.fillForm();
        this.updateCompletion();
        await this.refreshRecommendations();

        this.saveBtn?.addEventListener('click', () => this.handleSave());
        this.saveBtnMobile?.addEventListener('click', () => this.handleSave());
        this.resetBtn?.addEventListener('click', () => this.showResetConfirm());
        this.interestSearch?.addEventListener('input', () => this.filterInterestTiles());
        this.resetConfirmCancel?.addEventListener('click', () => this.hideResetConfirm());
        this.resetConfirmOk?.addEventListener('click', () => this.performReset());
        this.durationSelect?.addEventListener('change', () => this.updateDurationStat());
        this.backBtn?.addEventListener('click', () => this.goBack());
        this.continueBtn?.addEventListener('click', () => {
            setGuestMode(true);
            this.navigate('main-menu');
        });

        document.addEventListener('profile-updated', () => {
            this.profile = loadProfile();
            this.updateCompletion();
            this.refreshRecommendations();
        });

        document.addEventListener('auth-changed', () => {
            this.renderUserSidebar();
            this.profile = loadProfile();
            this.fillForm();
        });
    }

    renderUserSidebar() {
        const user = getCurrentUser();
        const authed = isAuthenticated();
        const name = this.profile.displayName || user?.displayName || 'Visitor';
        const email = user?.email || (authed ? '' : 'Guest mode — saved locally on this device');
        const initial = (name.charAt(0) || 'V').toUpperCase();

        if (this.userNameEl) this.userNameEl.textContent = name;
        if (this.userEmailEl) this.userEmailEl.textContent = email;
        if (this.avatarEl) this.avatarEl.textContent = initial;
        if (this.accountBadge) {
            this.accountBadge.textContent = authed ? 'Signed in' : 'Guest';
            this.accountBadge.classList.toggle('is-signed-in', authed);
        }
        if (this.statInterests) {
            const n = this.profile.interests?.length || 0;
            this.statInterests.textContent = n ? `${n} selected` : 'None';
        }
        this.updateDurationStat();
    }

    updateDurationStat() {
        if (!this.statDuration || !this.durationSelect) return;
        const opt = this.durationSelect.selectedOptions[0];
        this.statDuration.textContent = opt?.value ? opt.textContent : 'Not set';
    }

    updateCompletion() {
        const pct = getProfileCompletion(this.profile);
        if (this.completionPct) this.completionPct.textContent = `${pct}%`;
        if (this.completionRing) {
            const offset = this.ringCircumference - (pct / 100) * this.ringCircumference;
            this.completionRing.style.strokeDashoffset = String(offset);
        }
    }

    updateSelectedCount() {
        const count = this.collectSelectedInterests().length;
        if (this.interestSelectedCount) {
            this.interestSelectedCount.textContent =
                count === 1 ? '1 selected' : `${count} selected`;
        }
        if (this.statInterests) {
            this.statInterests.textContent = count ? `${count} selected` : 'None';
        }
    }

    filterInterestTiles() {
        const query = (this.interestSearch?.value || '').trim().toLowerCase();
        this.querySelectorAll('.interest-tile').forEach((tile) => {
            const text = tile.textContent.toLowerCase();
            tile.classList.toggle('is-hidden', query && !text.includes(query));
        });
    }

    fillForm() {
        if (this.nameInput) this.nameInput.value = this.profile.displayName || '';
        if (this.durationSelect) this.durationSelect.value = this.profile.visitDuration || '';
    }

    renderDurationOptions() {
        if (!this.durationSelect || !this.config?.visit_durations) return;
        const options = this.config.visit_durations
            .map(d => `<option value="${d.id}">${d.label}</option>`)
            .join('');
        this.durationSelect.innerHTML =
            `<option value="">— Select visit duration —</option>${options}`;
        this.durationSelect.value = this.profile.visitDuration || '';
        this.updateDurationStat();
    }

    renderInterestTiles() {
        if (!this.interestsGrid || !this.config?.interests) return;
        this.interestsGrid.innerHTML = '';

        for (const interest of this.config.interests) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'interest-tile';
            btn.dataset.interestId = interest.id;
            if (this.profile.interests.includes(interest.id)) {
                btn.classList.add('selected');
            }

            btn.innerHTML = `
                <span class="tile-check"><i class="fas fa-check"></i></span>
                <span class="tile-icon"><i class="fas ${interest.icon || 'fa-star'}"></i></span>
                <span class="tile-title">${this.escape(interest.label)}</span>
                <span class="tile-desc">${this.escape(interest.description || '')}</span>
            `;

            btn.addEventListener('click', () => {
                btn.classList.toggle('selected');
                this.updateSelectedCount();
            });
            this.interestsGrid.appendChild(btn);
        }
        this.updateSelectedCount();
    }

    collectSelectedInterests() {
        return [...this.querySelectorAll('.interest-tile.selected')]
            .map(el => el.dataset.interestId)
            .filter(Boolean);
    }

    showResetConfirm() {
        this.resetConfirmBar?.classList.remove('hidden');
        this.resetConfirmOk?.focus();
    }

    hideResetConfirm() {
        this.resetConfirmBar?.classList.add('hidden');
    }

    async performReset() {
        this.hideResetConfirm();
        if (this.resetBtn) this.resetBtn.disabled = true;
        if (this.saveBtn) this.saveBtn.disabled = true;
        if (this.saveBtnMobile) this.saveBtnMobile.disabled = true;
        if (this.resetConfirmOk) this.resetConfirmOk.disabled = true;

        try {
            this.profile = await resetProfile();
            this.fillForm();
            this.renderInterestTiles();
            this.renderUserSidebar();
            this.updateCompletion();
            await this.refreshRecommendations();
            this.showToast('Profile options reset.', 'success');
        } catch {
            this.showToast('Could not reset profile. Please try again.', 'error');
        } finally {
            if (this.resetBtn) this.resetBtn.disabled = false;
            if (this.saveBtn) this.saveBtn.disabled = false;
            if (this.saveBtnMobile) this.saveBtnMobile.disabled = false;
            if (this.resetConfirmOk) this.resetConfirmOk.disabled = false;
        }
    }

    async handleSave() {
        const interests = this.collectSelectedInterests();
        const visitDuration = this.durationSelect?.value || '';
        if (!interests.length) {
            this.showToast('Please select at least one interest.', 'error');
            return;
        }
        if (!visitDuration) {
            this.showToast('Please select how long your visit will be.', 'error');
            return;
        }

        if (this.saveBtn) this.saveBtn.disabled = true;
        if (this.saveBtnMobile) this.saveBtnMobile.disabled = true;
        this.profile = await saveProfile({
            displayName: this.nameInput?.value?.trim() || '',
            interests,
            visitDuration
        });

        this.renderUserSidebar();
        this.updateCompletion();
        await this.refreshRecommendations();
        if (this.saveBtn) this.saveBtn.disabled = false;
        if (this.saveBtnMobile) this.saveBtnMobile.disabled = false;
        this.showToast('Profile saved successfully.', 'success');
    }

    async refreshRecommendations() {
        const interests = this.profile.interests || [];
        const hasRecs = interests.length > 0;

        this.emptyRec?.classList.toggle('hidden', hasRecs);
        this.recSection?.classList.toggle('hidden', !hasRecs);

        if (!hasRecs) return;

        const { exhibitions, rooms } = await fetchRecommendations(
            this.profile,
            this.allRooms,
            this.allExhibitions
        );

        this.renderRecGrid(this.recExhibitions, exhibitions, 'exhibition');
        this.renderRecGrid(this.recRooms, rooms, 'room');
    }

    renderRecGrid(container, items, type) {
        if (!container) return;
        if (!items.length) {
            container.innerHTML = `<p class="rec-empty-pro">No matches in this category.</p>`;
            return;
        }

        container.innerHTML = items.map(item => {
            const badge = type === 'exhibition'
                ? (item.status === 'current' ? 'Now open' : item.status === 'future' ? 'Future' : 'Exhibition')
                : 'Room';
            const title = type === 'exhibition' ? item.title : item.name;
            const topicsLine = type === 'exhibition' && item.topics?.length
                ? item.topics.slice(0, 3).join(' · ')
                : '';
            const meta = type === 'exhibition'
                ? [item.museum || '', topicsLine].filter(Boolean).join(' · ')
                : `${this.formatType(item.type)} · Floor ${item.floor ?? '—'}`;

            return `
                <article class="profile-rec-card rec-card-pro" data-id="${item.id}" data-type="${type}">
                    <span class="rec-type-badge">${badge}</span>
                    <h4>${this.escape(title)}</h4>
                    <p class="rec-meta-pro">${this.escape(meta)}</p>
                    <p class="rec-reason-pro">${this.escape(item.matchReason || '')}</p>
                </article>
            `;
        }).join('');

        container.querySelectorAll('.rec-card-pro').forEach(card => {
            card.addEventListener('click', () => {
                setGuestMode(true);
                const id = card.dataset.id;
                const cardType = card.dataset.type;
                this.navigate(
                    cardType === 'exhibition' ? 'exhibitions-guide' : 'palace-guide',
                    id,
                    cardType
                );
            });
        });
    }

    formatType(type) {
        if (!type) return 'Space';
        return type.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
    }

    goBack() {
        if (canAccessApp()) {
            this.navigate('main-menu');
        } else {
            this.navigate('auth');
        }
    }

    navigate(section, highlightId, highlightType) {
        const detail = { section };
        if (highlightId) {
            detail.highlightId = highlightId;
            detail.highlightType = highlightType;
        }
        this.dispatchEvent(new CustomEvent('navigate', { detail, bubbles: true, composed: true }));
    }

    escape(text) {
        const div = document.createElement('div');
        div.textContent = text || '';
        return div.innerHTML;
    }

    showToast(message, type) {
        const toast = document.getElementById('toast');
        if (!toast) return;
        toast.textContent = message;
        toast.className = `toast show ${type}`;
        setTimeout(() => toast.classList.remove('show'), 3000);
    }
}

customElements.define('profile-page', ProfilePage);
