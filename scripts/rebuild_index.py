# -*- coding: utf-8 -*-
"""Restore full index.html and inject professional profile page."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "templates" / "index.html"

D = "d" + "iv"

def T(s):
    return s.replace("[[D]]", D)

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Iași Smart Guide</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}?v=3.1">
    <link rel="stylesheet" href="{{ url_for('static', filename='css/auth-profile.css') }}?v=5.0">
<script type="module">
    console.log("MODULE INLINE WORKS");
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=TASA+Orbiter:wght@400..800&display=swap" rel="stylesheet">

</head>
<body>
    <!-- AUTH VIEW -->
    <[[D]] class="app-view" id="authView">
        <auth-page></auth-page>
    </[[D]]>

    <!-- MAIN MENU VIEW -->
    <[[D]] class="app-view hidden" id="mainMenuView">
        <main-menu></main-menu>
    </[[D]]>

    <!-- PROFILE VIEW -->
    <[[D]] class="app-view hidden" id="profileView">
        <profile-page></profile-page>
    </[[D]]>
"""

BODY_GUIDES = ""

# Read rest from existing file from palace guide onward
text = INDEX.read_text(encoding="utf-8")
palace_start = text.find("    <!-- PALACE GUIDE VIEW -->")
if palace_start < 0:
    palace_start = text.find('<[[D]] class="app-view hidden" id="palaceGuideView">')
if palace_start < 0:
    palace_start = text.find('id="palaceGuideView"')
    palace_start = text.rfind("    <!--", 0, palace_start)

tail = text[palace_start:]
# Fix guide containers to theme-navy if missing
tail = tail.replace(
    '<main class="app-container gradient-background" data-sidebar-state="closed">',
    '<main class="app-container gradient-background theme-navy" data-sidebar-state="closed">',
)

AUTH_TPL = T("""
    <template id="auth-page-template">
        <[[D]] class="auth-shell auth-shell-pro">
            <aside class="auth-brand">
                <p class="auth-brand-logo">Iași Smart Guide</p>
                <[[D]] class="auth-brand-main">
                    <h1 id="authBrandTitle">Your cultural companion in Iași</h1>
                    <p id="authBrandText1" class="auth-brand-text">Sign in to sync your visitor profile across devices, or continue as a guest and explore the Palace of Culture, transport routes, and exhibitions.</p>
                    <p id="authBrandText2" class="auth-brand-text">Personalized recommendations and AI guides adapt to your interests and visit duration.</p>
                </[[D]]>
                <p class="auth-brand-footer">Palace of Culture · Iași, Romania</p>
            </aside>
            <[[D]] class="auth-panel">
                <[[D]] class="auth-form-wrap">
                    <h2 id="authCardTitle" class="auth-form-title">Sign in</h2>
                    <p id="authCardSubtitle" class="auth-form-subtitle">Use your email and password to continue</p>
                    <[[D]] class="auth-tabs" role="tablist">
                        <button type="button" class="auth-tab active" data-mode="login" role="tab">Sign in</button>
                        <button type="button" class="auth-tab" data-mode="register" role="tab">Register</button>
                    </[[D]]>
                    <[[D]] id="authError" class="auth-error" role="alert"></[[D]]>
                    <form id="authForm" novalidate>
                        <[[D]] class="auth-name-slot">
                            <[[D]] class="auth-field auth-field-name">
                                <label for="authDisplayName">Full name</label>
                                <input type="text" id="authDisplayName" class="auth-input" placeholder="e.g. John Collins" maxlength="80" autocomplete="name" />
                            </[[D]]>
                        </[[D]]>
                        <[[D]] class="auth-field">
                            <label for="authEmail">Email</label>
                            <input type="email" id="authEmail" class="auth-input" placeholder="name@email.com" required autocomplete="email" />
                        </[[D]]>
                        <[[D]] class="auth-field">
                            <label for="authPassword">Password</label>
                            <input type="password" id="authPassword" class="auth-input" placeholder="At least 6 characters" required autocomplete="current-password" minlength="6" />
                        </[[D]]>
                        <button type="submit" id="authSubmitBtn" class="btn-auth-continue">Continue</button>
                    </form>
                    <[[D]] class="auth-form-links">
                        <button type="button" class="auth-link-muted btn-guest">← Continue as guest</button>
                        <a href="#" class="auth-link-muted auth-link-profile">Set up visitor profile →</a>
                    </[[D]]>
                </[[D]]>
            </[[D]]>
        </[[D]]>
    </template>
""")

MENU_TPL = T("""
    <template id="main-menu-template">
        <[[D]] class="menu-pro">
            <header class="menu-pro-header">
                <[[D]] class="menu-pro-header-actions">
                    <p id="menuUserGreeting" class="menu-pro-user hidden"></p>
                    <button type="button" class="menu-pro-btn menu-pro-btn-ghost btn-menu-profile">
                        <i class="fas fa-user" aria-hidden="true"></i>
                        <span>My profile</span>
                    </button>
                    <button type="button" class="menu-pro-btn menu-pro-btn-ghost btn-back-sign-in">
                        <i class="fas fa-right-to-bracket" aria-hidden="true"></i>
                        <span>Sign in</span>
                    </button>
                    <button type="button" class="menu-pro-btn menu-pro-btn-ghost btn-menu-logout hidden" id="menuLogoutBtn">
                        <i class="fas fa-sign-out-alt" aria-hidden="true"></i>
                        <span>Sign out</span>
                    </button>
                </[[D]]>
            </header>
            <main class="menu-pro-main">
                <[[D]] class="menu-pro-hero">
                    <span class="menu-pro-badge">Visitor hub</span>
                    <h1 class="menu-pro-title">Plan your visit to the Palace of Culture</h1>
                    <p class="menu-pro-subtitle">Explore Iași's cultural heritage with AI-guided tours, personalized recommendations, and live transport information.</p>
                </[[D]]>
                <[[D]] class="menu-pro-grid">
                    <button type="button" class="menu-pro-card btn-palace-guide">
                        <[[D]] class="menu-pro-card-icon"><i class="fas fa-landmark" aria-hidden="true"></i></[[D]]>
                        <[[D]] class="menu-pro-card-body">
                            <span class="menu-pro-card-tag">Guide</span>
                            <h2>Palace of Culture</h2>
                            <p>Rooms, museums, history, and architecture with your AI tour guide.</p>
                            <span class="menu-pro-card-cta">Open guide <i class="fas fa-arrow-right" aria-hidden="true"></i></span>
                        </[[D]]>
                    </button>
                    <button type="button" class="menu-pro-card btn-transport-guide">
                        <[[D]] class="menu-pro-card-icon"><i class="fas fa-bus" aria-hidden="true"></i></[[D]]>
                        <[[D]] class="menu-pro-card-body">
                            <span class="menu-pro-card-tag">Transport</span>
                            <h2>Public transportation</h2>
                            <p>Tram and bus routes, schedules, and fares across Iași.</p>
                            <span class="menu-pro-card-cta">Open guide <i class="fas fa-arrow-right" aria-hidden="true"></i></span>
                        </[[D]]>
                    </button>
                    <button type="button" class="menu-pro-card btn-exhibitions-guide">
                        <[[D]] class="menu-pro-card-icon"><i class="fas fa-palette" aria-hidden="true"></i></[[D]]>
                        <[[D]] class="menu-pro-card-body">
                            <span class="menu-pro-card-tag">Exhibitions</span>
                            <h2>Temporary exhibitions</h2>
                            <p>Current, upcoming, and past shows at the palace.</p>
                            <span class="menu-pro-card-cta">Open guide <i class="fas fa-arrow-right" aria-hidden="true"></i></span>
                        </[[D]]>
                    </button>
                </[[D]]>
            </main>
            <footer class="menu-pro-footer">
                <p>© Iași Smart Guide · Cultural heritage for international visitors</p>
            </footer>
        </[[D]]>
    </template>
""")

import importlib.util
spec = importlib.util.spec_from_file_location("bpt", Path(__file__).parent / "build_profile_template.py")
bpt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bpt)
PROFILE_HTML = bpt.HEADER + bpt.block() + bpt.FOOTER

ROUTE_TPL = T("""
    <template id="route-item-template">
        <[[D]] class="route-item">
            <[[D]] class="route-badge">
                <span class="route-number"></span>
            </[[D]]>
            <[[D]] class="route-body">
                <[[D]] class="route-name"></[[D]]>
                <[[D]] class="route-meta">
                    <span class="route-type-badge">
                        <i class="route-type-icon" aria-hidden="true"></i>
                        <span class="route-type-label"></span>
                    </span>
                </[[D]]>
            </[[D]]>
        </[[D]]>
    </template>
""")

# Splice tail: remove old main-menu and add templates before back-to-menu
menu_start = tail.find('<template id="main-menu-template">')
menu_end = tail.find('</template>', menu_start) + len('</template>')
tail = tail[:menu_start] + MENU_TPL + "\n\n" + tail[menu_end:]

route_start = tail.find('<template id="route-item-template">')
route_end = tail.find('</template>', route_start) + len('</template>')
tail = tail[:route_start] + ROUTE_TPL + "\n" + tail[route_end:]

# Insert auth + profile templates before main-menu
tail = AUTH_TPL + "\n\n" + PROFILE_HTML + "\n\n" + tail

# Update script version
tail = tail.replace(
    "js/main.js') }}?v=2.1",
    "js/main.js') }}?v=3.3",
)

out = T(HEAD) + BODY_GUIDES + tail
INDEX.write_text(out, encoding="utf-8")
print("Rebuilt", INDEX, "chars:", len(out))
