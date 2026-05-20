#!/usr/bin/env python3
"""Generate title override candidates from images3 filenames."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "static" / "images3"

RO_CHAR = re.compile(r"[ăâîșțşţãĂÂÎȘȚŞŢÃ]")
RO_START = re.compile(
    r"^(expozi|expozit|colec|manifest|festival|salon|vernisaj|simpozion|"
    r"zbucium|ecleraj|mareșal|mareşal|transfig|foto-documentar|fotodocumentar|"
    r"școala|scola|temporar|internațional|international de|bienalei|polonezii|"
    r"spații|spatii|olfactiv|întâlnire|intalnire|românia e|romania e|expresii|"
    r"oglindea|minerale|donatii|donatii|pictura de|of painting ecleraj)",
    re.I,
)

FILENAME_RE = re.compile(r"^(20\d{2})\s+(?:(future|past)\s+)?(.+)$", re.I)
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def parse_stem(stem: str):
    m = FILENAME_RE.match(stem.strip())
    if m:
        return m.group(3).strip()
    return stem


def title_case(text: str) -> str:
    words = text.split()
    skip = {"of", "at", "and", "with", "from", "for", "in", "on", "the", "a", "an", "to", "by"}
    out = []
    for i, w in enumerate(words):
        if i > 0 and w.lower() in skip:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:] if w else w)
    return " ".join(out)


def looks_english(raw: str) -> bool:
    if RO_CHAR.search(raw):
        return False
    if RO_START.search(raw.strip()):
        return False
    if re.search(r"\b(de|din|și|si|la|pentru|ediția|editia|expozi|prezentat|deschis)\b", raw, re.I):
        return False
    return True


def main():
    needs = []
    auto = {}
    for f in sorted(IMAGES.iterdir()):
        if f.suffix.lower() not in IMAGE_EXTS:
            continue
        raw = parse_stem(f.stem)
        if looks_english(raw):
            auto[f.name] = title_case(raw)
        else:
            needs.append(f.name)

    out = {"auto_english": auto, "needs_manual": needs}
    Path(ROOT / "title_override_draft.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"auto: {len(auto)}, manual: {len(needs)}")


if __name__ == "__main__":
    main()
