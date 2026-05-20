from pathlib import Path

p = Path(__file__).resolve().parents[1] / "templates" / "index.html"
t = p.read_text(encoding="utf-8")
if "/tranzy" in t:
    print("already patched")
    raise SystemExit(0)

needle = '                    <button type="button" class="menu-pro-card btn-transport-guide">'
insert = """                    <a href="/tranzy" class="menu-pro-card" style="text-decoration:none;color:inherit;border:2px solid #2dd4bf;">
                        <div class="menu-pro-card-icon" style="background:rgba(45,212,191,.2)"><i class="fas fa-satellite-dish" aria-hidden="true"></i></div>
                        <motion.div class="menu-pro-card-body">
                            <span class="menu-pro-card-tag" style="color:#5eead4">LIVE</span>
                            <h2>Tranzy — dovadă API</h2>
                            <p>GPS live, hartă, opriri. Pagină simplă.</p>
                            <span class="menu-pro-card-cta">Deschide /tranzy <i class="fas fa-arrow-right" aria-hidden="true"></i></span>
                        </div>
                    </a>
"""
insert = insert.replace("motion.div", "div")

if needle not in t:
    print("needle not found")
    raise SystemExit(1)

t = t.replace(needle, insert + needle, 1)
p.write_text(t, encoding="utf-8")
print("ok")
