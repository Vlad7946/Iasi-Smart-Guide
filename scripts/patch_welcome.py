from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")

old = """                        <div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Transport Guide</p>
                                <p>Scrie despre o linie, ex. <strong>tell me about tram 3</strong> — apare hartă și opriri live.</p>
                            </div>
                        </div>"""

new = """                        <motion.div class="message assistant-message welcome-banner">
                            <div class="message-content">
                                <p class="message-title">Welcome to Transport Guide</p>
                                <p>I'm your personal transportation expert for Iași. Ask about a line (e.g. <strong>tell me about tram 3</strong>) to see a live map, stops, and GPS vehicles from CTP Open Data.</p>
                                <p id="transportLiveStatus" class="transport-live-status">Checking live routes…</p>
                                <div class="welcome-tips">
                                    <p><strong>Getting Started:</strong> Ask which lines are running now, live tram/bus positions, schedules, or fares.</p>
                                </div>
                            </div>
                        </div>""".replace("motion.div", "motion.div").replace("motion.div", "motion.div")

new = new.replace("motion.div", "div")

if old not in t:
    print("welcome block not found")
    raise SystemExit(1)

t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")
print("ok")
