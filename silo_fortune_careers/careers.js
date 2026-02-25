/* ===== CAREERS SITE — SHARED UTILITIES ===== */

// ── API Base URL ──────────────────────────────────────────────────────────────
const API_BASE_URL = (window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost')
    ? 'http://127.0.0.1:8002'
    : window.location.origin;

// ── Main site URL (auto-detects local dev vs production) ─────────────────────
// Local:      main site runs on port 8001  → http://127.0.0.1:8001
// Production: careers.silofortune.com      → https://silofortune.com
const MAIN_SITE_URL = (window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost')
    ? 'http://127.0.0.1:8001'
    : 'https://silofortune.com';

// ── Toast Notifications ───────────────────────────────────────────────────────
function showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.transition = 'opacity 0.35s ease, transform 0.35s ease';
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(30px)';
        setTimeout(() => toast.remove(), 350);
    }, duration);
}

// ── Auth helpers ──────────────────────────────────────────────────────────────
function getToken() { return localStorage.getItem('candidate_token'); }
function getCandidateName() { return localStorage.getItem('candidate_name') || ''; }

function logout() {
    localStorage.removeItem('candidate_token');
    localStorage.removeItem('candidate_name');
    window.location.href = 'index.html';
}

// ── Navbar scroll effect ──────────────────────────────────────────────────────
function initNavScroll() {
    const nav = document.querySelector('.navbar');
    if (!nav) return;
    const update = () => nav.classList.toggle('scrolled', window.scrollY > 20);
    window.addEventListener('scroll', update, { passive: true });
    update();
}

// ── Mobile nav toggle ─────────────────────────────────────────────────────────
function initMobileNav() {
    const toggle = document.getElementById('navToggle');
    const links = document.querySelector('.nav-links');
    if (!toggle || !links) return;
    toggle.addEventListener('click', () => {
        links.classList.toggle('open');
        toggle.classList.toggle('active');
    });
    // close on link click
    links.querySelectorAll('a').forEach(a => {
        a.addEventListener('click', () => {
            links.classList.remove('open');
            toggle.classList.remove('active');
        });
    });
}

// ── Update nav auth state ─────────────────────────────────────────────────────
function updateNavAuth() {
    const authItem = document.getElementById('authNavItem');
    if (!authItem) return;
    const token = getToken();
    if (!token) { return; } // keep login button

    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        // Expired?
        if (payload.exp && payload.exp * 1000 < Date.now()) {
            localStorage.removeItem('candidate_token');
            localStorage.removeItem('candidate_name');
            return;
        }
        const name = payload.full_name || payload.sub.split('@')[0];
        const initial = name.charAt(0).toUpperCase();
        authItem.innerHTML = `
            <div class="nav-user">
                <div class="nav-avatar">${initial}</div>
                <span>${name.split(' ')[0]}</span>
                <button class="btn-logout" onclick="logout()">Logout</button>
            </div>`;
    } catch (e) { /* malformed token */ }
}

// ── DOMContentLoaded ──────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initNavScroll();
    initMobileNav();
    updateNavAuth();

    // Wire up "← Main site" back button with the correct URL for this environment
    document.querySelectorAll('.nav-back-btn').forEach(btn => {
        btn.href = MAIN_SITE_URL;
    });
});
