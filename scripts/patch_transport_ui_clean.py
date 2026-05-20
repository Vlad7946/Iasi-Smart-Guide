from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")

old = """            <transport-guide>
                <div class="tranzy-live-panel" id="tranzyLivePanel">
                    <div class="tranzy-live-panel-head">
                        <span class="tranzy-live-dot" aria-hidden="true"></span>
                        LIVE · Tranzy Open Data · CTP Iași
                    </div>
                    <div id="tranzyLivePanelBody" class="tranzy-live-panel-body">Se încarcă datele live…</div>
                    <motion.div class="tranzy-quick-btns">
                        <button type="button" class="tranzy-quick-btn" data-line="tram 3">Tram 3</button>
                        <button type="button" class="tranzy-quick-btn" data-line="tram 5">Tram 5</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 20">Bus 20</button>
                        <button type="button" class="tranzy-quick-btn" data-line="bus 36">Bus 36</button>
                    </div>
                </div>
                <div id="transportLivePreview" class="transport-live-preview">
                    <p class="transport-preview-loading">Se încarcă tramvaiul 5 (Tranzy)…</p>
                </div>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot">
                        <div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Transport Guide</p>
                                <p>Date live CTP Iași. Apasă Tram 5 sau scrie „tram 3” mai jos.</p>
                                <p id="transportLiveStatus" class="transport-live-status">…</p>
                            </div>
                        </div>
                    </div>
                </div>
                <chat-input></chat-input>
            </transport-guide>""".replace("motion.div", "div")

new = """            <transport-guide>
                <div class="tranzy-live-panel" id="tranzyLivePanel">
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
                    <div id="transportLivePreview" class="transport-preview-inner"></motion.div>
                </section>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot"></div>
                </div>
                <chat-input></chat-input>
            </transport-guide>""".replace("</motion.div>", "</div>").replace("<motion.div", "<div")

if old not in t:
    print("block not found")
    raise SystemExit(1)

t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("ok")
