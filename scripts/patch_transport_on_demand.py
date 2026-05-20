from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")

# Remove Tranzy menu card
menu = """                    <a href="/tranzy" class="menu-pro-card" style="text-decoration:none;color:inherit;border:2px solid #2dd4bf;">
                        <div class="menu-pro-card-icon" style="background:rgba(45,212,191,.2)"><i class="fas fa-satellite-dish" aria-hidden="true"></i></div>
                        <div class="menu-pro-card-body">
                            <span class="menu-pro-card-tag" style="color:#5eead4">LIVE</span>
                            <h2>Tranzy — dovadă API</h2>
                            <p>GPS live, hartă, opriri. Pagină simplă.</p>
                            <span class="menu-pro-card-cta">Deschide /tranzy <i class="fas fa-arrow-right" aria-hidden="true"></i></span>
                        </div>
                    </a>
"""
if menu in t:
    t = t.replace(menu, "")
    print("removed menu card")

old_tg = """            <transport-guide>
                <div class="tranzy-live-panel" id="tranzyLivePanel">
                    <motion.div class="tranzy-status-row">
                        <span class="tranzy-live-dot" aria-hidden="true"></span>
                        <span id="tranzyLivePanelBody" class="tranzy-status-text">Se încarcă…</span>
                    </div>
                    <p class="tranzy-pick-label">Alege linia (date live Tranzy):</p>
                    <div class="tranzy-quick-btns">
                        <button type="button" class="tranzy-quick-btn" data-line="tram 3">Tram 3</button>
                        <button type="button" class="tranzy-quick-btn is-active" data-line="tram 5">Tram 5</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 20">Bus 20</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 36">Bus 36</button>
                    </div>
                </div>
                <section class="transport-live-preview" aria-label="Detalii linie">
                    <h3 class="transport-preview-heading">Detalii linie</h3>
                    <div id="transportLivePreview" class="transport-preview-inner"></div>
                </section>
                <div class="chat-messages" id="transportChatMessages">
                    <motion.div class="messages-slot"></motion.div>
                </div>
                <chat-input></chat-input>
            </transport-guide>""".replace("motion.div", "motion.div")

old_tg = """            <transport-guide>
                <motion.div class="tranzy-live-panel" id="tranzyLivePanel">
                    <div class="tranzy-status-row">
                        <span class="tranzy-live-dot" aria-hidden="true"></span>
                        <span id="tranzyLivePanelBody" class="tranzy-status-text">Se încarcă…</span>
                    </div>
                    <p class="tranzy-pick-label">Alege linia (date live Tranzy):</p>
                    <div class="tranzy-quick-btns">
                        <button type="button" class="tranzy-quick-btn" data-line="tram 3">Tram 3</button>
                        <button type="button" class="tranzy-quick-btn is-active" data-line="tram 5">Tram 5</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 20">Bus 20</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 36">Bus 36</button>
                    </div>
                </div>
                <section class="transport-live-preview" aria-label="Detalii linie">
                    <h3 class="transport-preview-heading">Detalii linie</h3>
                    <div id="transportLivePreview" class="transport-preview-inner"></div>
                </section>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot"></div>
                </div>
                <chat-input></chat-input>
            </transport-guide>""".replace("<motion.div", "<div").replace("</motion.div>", "</div>")

new_tg = """            <transport-guide>
                <section id="transportTranzyBlock" class="transport-tranzy-block" hidden aria-label="Date live Tranzy">
                    <h3 class="transport-preview-heading">Date live · Tranzy</h3>
                    <div id="transportLivePreview" class="transport-preview-inner"></div>
                </section>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot">
                        <div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Transport Guide</p>
                                <p>Întreabă despre o linie, de ex. <strong>tell me about tram 3</strong> — vei vedea hartă, opriri și GPS live.</p>
                            </div>
                        </div>
                    </div>
                </div>
                <chat-input></chat-input>
            </transport-guide>"""

if old_tg in t:
    t = t.replace(old_tg, new_tg, 1)
    print("updated transport-guide")
else:
    print("transport-guide block not found")

p.write_text(t, encoding="utf-8")
