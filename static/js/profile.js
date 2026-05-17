/**
 * User profile — localStorage + server sync when authenticated
 */

import { getCurrentUser, isAuthenticated } from './auth.js';

const PROFILE_STORAGE_KEY = 'iasiGuideProfile';

const DEFAULT_PROFILE = {
    displayName: '',
    interests: [],
    visitDuration: '',
    updatedAt: null
};

function storageKey() {
    const user = getCurrentUser();
    return user?.id ? `${PROFILE_STORAGE_KEY}_${user.id}` : PROFILE_STORAGE_KEY;
}

export function getDefaultProfile() {
    return { ...DEFAULT_PROFILE };
}

export async function resetProfile() {
    const cleared = { ...DEFAULT_PROFILE, updatedAt: new Date().toISOString() };
    localStorage.setItem(storageKey(), JSON.stringify(cleared));

    if (isAuthenticated()) {
        try {
            const res = await fetch('/api/auth/profile', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({
                    displayName: '',
                    interests: [],
                    visitDuration: DEFAULT_PROFILE.visitDuration
                })
            });
            if (res.ok) {
                const { fetchSession } = await import('./auth.js');
                await fetchSession();
            }
        } catch (err) {
            console.warn('Server profile reset failed', err);
        }
    }

    document.dispatchEvent(new CustomEvent('profile-updated', {
        detail: cleared,
        bubbles: true
    }));
    return cleared;
}

export function loadProfile() {
    const user = getCurrentUser();
    if (user?.profile) {
        return {
            ...DEFAULT_PROFILE,
            ...user.profile,
            displayName: user.profile.displayName || user.displayName || '',
            interests: Array.isArray(user.profile.interests) ? user.profile.interests : []
        };
    }

    try {
        const raw = localStorage.getItem(storageKey());
        if (!raw) return { ...DEFAULT_PROFILE };
        const parsed = JSON.parse(raw);
        return {
            ...DEFAULT_PROFILE,
            ...parsed,
            interests: Array.isArray(parsed.interests) ? parsed.interests : []
        };
    } catch {
        return { ...DEFAULT_PROFILE };
    }
}

export async function saveProfile(profile) {
    const toSave = {
        ...profile,
        interests: Array.isArray(profile.interests) ? profile.interests : [],
        updatedAt: new Date().toISOString()
    };

    localStorage.setItem(storageKey(), JSON.stringify(toSave));

    if (isAuthenticated()) {
        try {
            const res = await fetch('/api/auth/profile', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({
                    displayName: toSave.displayName,
                    interests: toSave.interests,
                    visitDuration: toSave.visitDuration
                })
            });
            if (res.ok) {
                const data = await res.json();
                if (data.user) {
                    const { fetchSession } = await import('./auth.js');
                    await fetchSession();
                }
            }
        } catch (err) {
            console.warn('Server profile sync failed', err);
        }
    }

    document.dispatchEvent(new CustomEvent('profile-updated', {
        detail: toSave,
        bubbles: true
    }));
    return toSave;
}

export function hasProfileInterests(profile = loadProfile()) {
    return Array.isArray(profile.interests) && profile.interests.length > 0;
}

export function getProfileForApi(profile = loadProfile()) {
    if (!hasProfileInterests(profile)) return null;
    return {
        displayName: profile.displayName || '',
        interests: profile.interests,
        visitDuration: profile.visitDuration || '2-3h'
    };
}

export function getProfileCompletion(profile = loadProfile()) {
    let score = 0;
    const name = (profile.displayName || '').trim();
    const duration = (profile.visitDuration || '').trim();
    const interestCount = profile.interests?.length || 0;

    if (name) score += 25;
    if (interestCount) score += Math.min(50, interestCount * 8);
    if (duration) score += 25;
    return Math.min(100, score);
}
