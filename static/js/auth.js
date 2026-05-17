/**
 * Authentication client — Flask session cookies
 */

const GUEST_KEY = 'iasiGuideGuest';

let currentUser = null;

export function isGuestMode() {
    return sessionStorage.getItem(GUEST_KEY) === '1';
}

export function setGuestMode(enabled = true) {
    if (enabled) {
        sessionStorage.setItem(GUEST_KEY, '1');
    } else {
        sessionStorage.removeItem(GUEST_KEY);
    }
}

export function getCurrentUser() {
    return currentUser;
}

export function isAuthenticated() {
    return Boolean(currentUser?.id);
}

export async function fetchSession() {
    try {
        const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
        const data = await res.json();
        if (data.authenticated && data.user) {
            currentUser = data.user;
            setGuestMode(false);
            document.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: currentUser } }));
            return currentUser;
        }
        currentUser = null;
        document.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: null } }));
        return null;
    } catch {
        currentUser = null;
        return null;
    }
}

export async function login(email, password, displayName = '') {
    const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ email, password, displayName })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Login failed');
    currentUser = data.user;
    setGuestMode(false);
    document.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: currentUser } }));
    return currentUser;
}

export async function register(email, password, displayName) {
    const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify({ email, password, displayName })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Registration failed');
    currentUser = data.user;
    setGuestMode(false);
    document.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: currentUser } }));
    return currentUser;
}

export async function logout() {
    await fetch('/api/auth/logout', {
        method: 'POST',
        credentials: 'same-origin'
    });
    currentUser = null;
    setGuestMode(false);
    document.dispatchEvent(new CustomEvent('auth-changed', { detail: { user: null } }));
}

export function canAccessApp() {
    return isAuthenticated() || isGuestMode();
}
