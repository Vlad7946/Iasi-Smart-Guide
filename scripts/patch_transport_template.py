from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")

old = """                <motion.div id="tranzyLivePanelBody" class="tranzy-live-panel-body">Connecting to api.tranzy.ai…</div>
            </div>
            <div class="chat-messages" id="transportChatMessages">""".replace("motion.div", "motion.div")

old = old.replace("motion.div", "motion.div")
# fix: use real div tag
old = """                <div id="tranzyLivePanelBody" class="tranzy-live-panel-body">Connecting to api.tranzy.ai…</div>
            </div>
            <div class="chat-messages" id="transportChatMessages">"""

new = """                <div id="tranzyLivePanelBody" class="tranzy-live-panel-body">Connecting to api.tranzy.ai…</div>
                <div class="tranzy-quick-btns">
                    <button type="button" class="tranzy-quick-btn" data-line="tram 3">Tram 3</button>
                    <button type="button" class="tranzy-quick-btn" data-line="tram 5">Tram 5</button>
                    <button type="button" class="tranzy-quick-btn" data-line="bus 20">Bus 20</button>
                    <button type="button" class="tranzy-quick-btn" data-line="bus 36">Bus 36</button>
                </div>
            </div>
            <motion.div id="transportLivePreview" class="transport-live-preview" aria-live="polite"></div>
            <div class="chat-messages" id="transportChatMessages">""".replace("motion.div", "div")

if old not in t:
    print("old block not found")
    raise SystemExit(1)

t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("patched template")
