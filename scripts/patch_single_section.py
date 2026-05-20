from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")

old = """            <transport-guide>
                <section id="transportTranzyBlock" class="transport-tranzy-block" hidden aria-label="Date live Tranzy">
                    <h3 class="transport-preview-heading">Date live · Tranzy</h3>
                    <div id="transportLivePreview" class="transport-preview-inner"></div>
                </section>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot">
                        <motion.div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Transport Guide</p>
                                <p>Întreabă despre o linie, de ex. <strong>tell me about tram 3</strong> — vei vedea hartă, opriri și GPS live.</p>
                            </div>
                        </div>
                    </div>
                </div>
                <chat-input></chat-input>
            </transport-guide>""".replace("motion.div", "div")

new = """            <transport-guide>
                <div class="chat-messages" id="transportChatMessages">
                    <div class="messages-slot">
                        <div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Transport Guide</p>
                                <p>Scrie despre o linie, ex. <strong>tell me about tram 3</strong> — apare hartă și opriri live.</p>
                            </div>
                        </div>
                    </div>
                </div>
                <chat-input></chat-input>
            </transport-guide>"""

if old not in t:
    print("transport-guide block not found")
    raise SystemExit(1)

t = t.replace(old, new, 1)

# Fix template too
old_tpl = """    <template id="transport-chat-template">
            <section id="transportTranzyBlock" class="transport-tranzy-block" hidden aria-label="Date live Tranzy">
                <h3 class="transport-preview-heading">Date live · Tranzy</h3>
                <div id="transportLivePreview" class="transport-preview-inner"></div>
            </section>
            <div class="chat-messages" id="transportChatMessages">
                <div class="messages-slot"></div>
            </div>
    </template>"""

new_tpl = """    <template id="transport-chat-template">
            <div class="chat-messages" id="transportChatMessages">
                <div class="messages-slot"></div>
            </div>
    </template>"""

if old_tpl in t:
    t = t.replace(old_tpl, new_tpl, 1)
    print("template ok")

p.write_text(t, encoding="utf-8")
print("ok")
