# -*- coding: utf-8 -*-
from pathlib import Path

def t(name, attrs="", close=False):
    if close:
        return f"</{name}>"
    return f"<{name}{attrs}>" if attrs else f"<{name}>"

path = Path(__file__).resolve().parent.parent / "templates" / "index.html"
text = path.read_text(encoding="utf-8")
text = text.replace("V</motion>", "V</div>")

start = text.index('                            <div class="profile-pro-avatar" id="profileAvatarLg">V</motion>')
end = text.index("        </div>\n    </template>\n\n<template id=\"back-to-menu-button-template\">")

d = "motion"  # will replace - NO use div
d = "motion"
# force div
d = "d" + "iv"

block = f"""                            {t(d, ' class="profile-pro-avatar" id="profileAvatarLg"')}V{t(d, close=True)}
                            <span class="profile-pro-avatar-status" id="profileAccountBadge">Guest</span>
                        {t(d, close=True)}
                        {t(d, ' class="profile-pro-hero-text"')}
                            <p class="profile-pro-eyebrow">Your visitor account</p>
                            <h1 class="profile-pro-name" id="profileUserName">Visitor</h1>
                            <p class="profile-pro-email" id="profileUserEmail">Guest mode — saved locally on this device</p>
                        {t(d, close=True)}
                    {t(d, close=True)}
                    {t(d, ' class="profile-pro-hero-metrics"')}
                        {t(d, ' class="profile-pro-ring" aria-label="Profile completion"')}
                            <svg viewBox="0 0 120 120" class="profile-pro-ring-svg" role="img" aria-hidden="true">
                                <circle class="profile-pro-ring-track" cx="60" cy="60" r="52"></circle>
                                <circle class="profile-pro-ring-progress" id="profileCompletionRing" cx="60" cy="60" r="52"></circle>
                            </svg>
                            {t(d, ' class="profile-pro-ring-label"')}
                                <strong id="profileCompletionPct">0%</strong>
                                <span>Complete</span>
                            {t(d, close=True)}
                        {t(d, close=True)}
                        {t(d, ' class="profile-pro-metric-cards"')}
                            <article class="profile-pro-metric">
                                <i class="fas fa-heart" aria-hidden="true"></i>
                                {t(d)}
                                    <span class="profile-pro-metric-label">Interests</span>
                                    <span class="profile-pro-metric-value" id="statInterests">None</span>
                                {t(d, close=True)}
                            </article>
                            <article class="profile-pro-metric">
                                <i class="fas fa-clock" aria-hidden="true"></i>
                                {t(d)}
                                    <span class="profile-pro-metric-label">Visit duration</span>
                                    <span class="profile-pro-metric-value" id="statDuration">Not set</span>
                                {t(d, close=True)}
                            </article>
                        {t(d, close=True)}
                    {t(d, close=True)}
                </section>

                <main class="profile-pro-layout">
                    <aside class="profile-pro-aside">
                        {t(d, ' class="profile-pro-tip-card"')}
                            <h3><i class="fas fa-lightbulb" aria-hidden="true"></i> How it works</h3>
                            <ol>
                                <li>Add your name and how long you are staying.</li>
                                <li>Pick topics you care about — we use them across all guides.</li>
                                <li>Save once; chat assistants and recommendations update instantly.</li>
                            </ol>
                        {t(d, close=True)}
                        {t(d, ' class="profile-pro-tip-card profile-pro-tip-card-muted"')}
                            <h3><i class="fas fa-shield-halved" aria-hidden="true"></i> Privacy</h3>
                            <p>Your preferences sync to your account when signed in. Guests keep data on this browser only.</p>
                        {t(d, close=True)}
                    </aside>

                    {t(d, ' class="profile-pro-content"')}
                        <section class="profile-pro-card">
                            <header class="profile-pro-card-head">
                                <span class="profile-pro-step">1</span>
                                {t(d)}
                                    <h2>Personal details</h2>
                                    <p>Shown in greetings and used to personalize your museum visit plan.</p>
                                {t(d, close=True)}
                            </header>
                            {t(d, ' class="profile-pro-form-grid"')}
                                {t(d, ' class="profile-pro-field"')}
                                    <label for="profileName">Full name</label>
                                    <input type="text" id="profileName" class="profile-pro-input" placeholder="e.g. Maria Popescu" maxlength="80" autocomplete="name" />
                                {t(d, close=True)}
                                {t(d, ' class="profile-pro-field"')}
                                    <label for="visitDuration">Planned visit length</label>
                                    <select id="visitDuration" class="profile-pro-select" title="Visit duration"></select>
                                {t(d, close=True)}
                            {t(d, close=True)}
                        </section>

                        <section class="profile-pro-card">
                            <header class="profile-pro-card-head">
                                <span class="profile-pro-step">2</span>
                                {t(d)}
                                    <h2>Interests &amp; topics</h2>
                                    <p>Choose everything that excites you — we will match exhibitions and palace rooms.</p>
                                {t(d, close=True)}
                            </header>
                            {t(d, ' class="profile-pro-interest-toolbar"')}
                                {t(d, ' class="profile-pro-search-wrap"')}
                                    <i class="fas fa-search" aria-hidden="true"></i>
                                    <input type="search" id="interestSearch" class="profile-pro-search" placeholder="Search interests…" autocomplete="off" />
                                {t(d, close=True)}
                                <span class="profile-pro-selected-pill" id="interestSelectedCount">0 selected</span>
                            {t(d, close=True)}
                            <div id="interestsGrid" class="profile-interests-grid"></div>
                        </section>

                        <motion id="emptyRecommendations" class="profile-pro-card profile-pro-empty">
"""

# I still have motion in emptyRecommendations - fix before running
block = block.replace("<motion id", "<div id").replace('d = "motion"', '')

path.write_text(text[:start] + block + text[end:], encoding="utf-8")
print("done", start, end)
