# -*- coding: utf-8 -*-
from pathlib import Path

D = "d" + "iv"

MIDDLE = r"""
                            <div class="profile-pro-avatar" id="profileAvatarLg">V</motion>
                            <span class="profile-pro-avatar-status" id="profileAccountBadge">Guest</span>
                        </div>
                        <div class="profile-pro-hero-text">
                            <p class="profile-pro-eyebrow">Your visitor account</p>
                            <h1 class="profile-pro-name" id="profileUserName">Visitor</h1>
                            <p class="profile-pro-email" id="profileUserEmail">Guest mode — saved locally on this device</p>
                        </div>
                    </div>
                    <div class="profile-pro-hero-metrics">
                        <div class="profile-pro-ring" aria-label="Profile completion">
                            <svg viewBox="0 0 120 120" class="profile-pro-ring-svg" role="img" aria-hidden="true">
                                <circle class="profile-pro-ring-track" cx="60" cy="60" r="52"></circle>
                                <circle class="profile-pro-ring-progress" id="profileCompletionRing" cx="60" cy="60" r="52"></circle>
                            </svg>
                            <div class="profile-pro-ring-label">
                                <strong id="profileCompletionPct">0%</strong>
                                <span>Complete</span>
                            </div>
                        </div>
                        <div class="profile-pro-metric-cards">
                            <article class="profile-pro-metric">
                                <i class="fas fa-heart" aria-hidden="true"></i>
                                <div>
                                    <span class="profile-pro-metric-label">Interests</span>
                                    <span class="profile-pro-metric-value" id="statInterests">None</span>
                                </div>
                            </article>
                            <article class="profile-pro-metric">
                                <i class="fas fa-clock" aria-hidden="true"></i>
                                <motion>
                                    <span class="profile-pro-metric-label">Visit duration</span>
                                    <span class="profile-pro-metric-value" id="statDuration">Not set</span>
                                </div>
                            </article>
                        </div>
                    </div>
                </section>

                <main class="profile-pro-layout">
                    <aside class="profile-pro-aside">
                        <div class="profile-pro-tip-card">
                            <h3><i class="fas fa-lightbulb" aria-hidden="true"></i> How it works</h3>
                            <ol>
                                <li>Add your name and how long you are staying.</li>
                                <li>Pick topics you care about — we use them across all guides.</li>
                                <li>Save once; chat assistants and recommendations update instantly.</li>
                            </ol>
                        </div>
                        <div class="profile-pro-tip-card profile-pro-tip-card-muted">
                            <h3><i class="fas fa-shield-halved" aria-hidden="true"></i> Privacy</h3>
                            <p>Your preferences sync to your account when signed in. Guests keep data on this browser only.</p>
                        </div>
                    </aside>

                    <div class="profile-pro-content">
                        <section class="profile-pro-card">
                            <header class="profile-pro-card-head">
                                <span class="profile-pro-step">1</span>
                                <div>
                                    <h2>Personal details</h2>
                                    <p>Shown in greetings and used to personalize your museum visit plan.</p>
                                </div>
                            </header>
                            <div class="profile-pro-form-grid">
                                <div class="profile-pro-field">
                                    <label for="profileName">Full name</label>
                                    <input type="text" id="profileName" class="profile-pro-input" placeholder="e.g. Maria Popescu" maxlength="80" autocomplete="name" />
                                </div>
                                <div class="profile-pro-field">
                                    <label for="visitDuration">Planned visit length</label>
                                    <select id="visitDuration" class="profile-pro-select" title="Visit duration"></select>
                                </div>
                            </div>
                        </section>

                        <section class="profile-pro-card">
                            <header class="profile-pro-card-head">
                                <span class="profile-pro-step">2</span>
                                <div>
                                    <h2>Interests &amp; topics</h2>
                                    <p>Choose everything that excites you — we will match exhibitions and palace rooms.</p>
                                </div>
                            </header>
                            <div class="profile-pro-interest-toolbar">
                                <div class="profile-pro-search-wrap">
                                    <i class="fas fa-search" aria-hidden="true"></i>
                                    <input type="search" id="interestSearch" class="profile-pro-search" placeholder="Search interests…" autocomplete="off" />
                                </div>
                                <span class="profile-pro-selected-pill" id="interestSelectedCount">0 selected</span>
                            </div>
                            <div id="interestsGrid" class="profile-interests-grid"></div>
                        </section>

                        <div id="emptyRecommendations" class="profile-pro-card profile-pro-empty">
                            <div class="profile-pro-empty-visual" aria-hidden="true">
                                <i class="fas fa-wand-magic-sparkles"></i>
                            </div>
                            <h3>Your curated picks appear here</h3>
                            <p>Save your profile with at least one interest to unlock exhibition and room recommendations tailored to you.</p>
                        </div>

                        <section id="recommendationsSection" class="profile-pro-card hidden">
                            <header class="profile-pro-card-head">
                                <span class="profile-pro-step">3</span>
                                <div>
                                    <h2>Curated for you</h2>
                                    <p>Hand-picked from the Palace of Culture based on your profile.</p>
                                </div>
                            </header>
                            <h3 class="profile-rec-group-title">Temporary exhibitions</h3>
                            <div id="recExhibitions" class="profile-rec-grid"></div>
                            <h3 class="profile-rec-group-title">Palace rooms &amp; museums</h3>
                            <div id="recRooms" class="profile-rec-grid"></div>
                        </section>
                    </div>
                </main>

                <footer class="profile-pro-footer">
                    <p>© Iași Smart Guide · Palace of Culture visitor experience</p>
                </footer>
            </div>

            <div class="profile-pro-mobile-bar">
                <button type="button" class="profile-pro-btn profile-pro-btn-primary profile-pro-btn-block" id="saveProfileBtnMobile">
                    <i class="fas fa-check" aria-hidden="true"></i>
                    <span>Save changes</span>
                </button>
            </div>
"""

HEADER = f"""    <template id="profile-page-template">
        <{D} class="profile-pro">
            <header class="profile-pro-nav">
                <{D} class="profile-pro-nav-start">
                    <button type="button" class="profile-pro-icon-btn btn-back-nav" title="Back" aria-label="Back">
                        <i class="fas fa-arrow-left" aria-hidden="true"></i>
                    </button>
                    <a class="profile-pro-brand" href="#" onclick="return false" aria-label="Iași Smart Guide">
                        <span class="profile-pro-brand-mark">ISG</span>
                        <span class="profile-pro-brand-text">Iași Smart Guide</span>
                    </a>
                </{D}>
                <{D} class="profile-pro-nav-actions">
                    <button type="button" class="profile-pro-btn profile-pro-btn-ghost btn-continue-guides">
                        <i class="fas fa-compass" aria-hidden="true"></i>
                        <span>Explore guides</span>
                    </button>
                    <button type="button" class="profile-pro-btn profile-pro-btn-ghost btn-reset-profile" id="resetProfileBtn">
                        <i class="fas fa-rotate-left" aria-hidden="true"></i>
                        <span>Reset</span>
                    </button>
                    <button type="button" class="profile-pro-btn profile-pro-btn-primary" id="saveProfileBtn">
                        <i class="fas fa-check" aria-hidden="true"></i>
                        <span>Save changes</span>
                    </button>
                </{D}>
            </header>

            <{D} id="resetConfirmBar" class="profile-reset-confirm hidden" role="alertdialog" aria-labelledby="resetConfirmTitle" aria-modal="true">
                <{D} class="profile-reset-confirm-text">
                    <strong id="resetConfirmTitle">Reset your visitor profile?</strong>
                    <p>This clears your display name, interests, visit duration, and profile strength.</p>
                </{D}>
                <{D} class="profile-reset-confirm-actions">
                    <button type="button" class="profile-pro-btn profile-pro-btn-ghost" id="resetConfirmCancel">Cancel</button>
                    <button type="button" class="profile-pro-btn profile-pro-btn-primary" id="resetConfirmOk">
                        <i class="fas fa-rotate-left" aria-hidden="true"></i>
                        <span>Reset profile</span>
                    </button>
                </{D}>
            </{D}>

            <{D} class="profile-pro-page">
                <section class="profile-pro-hero">
                    <{D} class="profile-pro-hero-main">
                        <{D} class="profile-pro-avatar-wrap">
"""

FOOTER = f"""
        </{D}>
    </template>"""

def block():
    middle = MIDDLE.replace("</motion>", f"</{D}>").replace("<motion>", f"<{D}>")
    return middle.replace("V</motion>", "V</div>")

def main():
    middle = block()
    content = HEADER + middle + FOOTER
    path = Path(__file__).resolve().parent.parent / "templates" / "index.html"
    text = path.read_text(encoding="utf-8")
    t_start = text.index('    <template id="profile-page-template">')
    t_end = text.index('    </template>', t_start) + len('    </template>')
    path.write_text(text[:t_start] + content + text[t_end:], encoding="utf-8")
    print("OK")

if __name__ == "__main__":
    main()
