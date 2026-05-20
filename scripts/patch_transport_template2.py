from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")
marker = '    <template id="transport-chat-template">'
start = t.find(marker)
if start < 0:
    raise SystemExit("start not found")
end = t.find("    </template>", start) + len("    </template>")
new = """    <template id="transport-chat-template">
            <section id="transportTranzyBlock" class="transport-tranzy-block" hidden aria-label="Date live Tranzy">
                <h3 class="transport-preview-heading">Date live · Tranzy</h3>
                <motion.div id="transportLivePreview" class="transport-preview-inner"></div>
            </section>
            <div class="chat-messages" id="transportChatMessages">
                <div class="messages-slot"></div>
            </div>
    </template>""".replace("motion.div", "div")
t = t[:start] + new + t[end:]
p.write_text(t, encoding="utf-8")
print("ok")
