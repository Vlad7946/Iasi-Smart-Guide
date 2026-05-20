#!/usr/bin/env python3
"""Audit exhibition titles for Romanian remnants or bad auto-translations."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "exhibitions_data.json"

RO_CHARS = set("ăâîșțĂÂÎȘȚşţã")

RO_WORDS = re.compile(
    r"\b("
    r"expozi|expozit|zi[tț]ia|zi[tț]ie|na[tț]ional|rom[aâ]n[eă]?|istorie|art[aă]|"
    r"pictur[aă]?|sculptur[aă]?|muzeu|palatul|colec[tț]ii|donat|restaur|etnograf|"
    r"stiin[tț]|razboi|r[aă]zboi|copil[aă]?|sarbatoare|biseric|moldov|"
    r"prezent|edi[tț]ia|vernisa[jj]|simpozion|fotograf|gravur[aă]?|"
    r"ceramic[aă]?|cucuteni|lansare|carte|saloane|bienal[aă]?|concurs|regulament|"
    r"manifestare|festival|salon|coiful|joben|procopiu|dragomirna|cantacuzino|"
    r"prin\b|pentru\b|unui\b|unei\b|intre\b|octombrie|noiembrie|decembrie|"
    r"feerie|cr[aă]ciun|ou[aă]|incondeiate|vasluian|ban[aă]tean|zestrea|"
    r"samaritenii|orfelinat|minoritate|patrimoniu|redescoperit|domneasc|"
    r"voievod|militar[aă]?|avia[tț]ie|numismatic|laborator|interactiv|"
    r"documentar[aă]?|temporar[aă]?|personal[aă]?|interna[tț]ional[aă]?"
    r")\b",
    re.I,
)

BAD_PATTERNS = re.compile(
    r"(Zi[tț]ia|Zi[tț]ie-|from Ia[sș]i O |Şi |si Imago|Prezent |Într-o |unit[aă]\"|"
    r"Heritagelui| - Exhibition$| Exhibition Exhibition|at Palace of Culture from)",
    re.I,
)

# Known proper nouns / acceptable non-English fragments
ALLOWLIST_SUBSTRINGS = [
    "brancusi", "brâncuși", "iasi", "iași", "cucuteni", "coandă", "coanda",
    "dostoievski", "chagall", "leonardo", "polska", "markowa", "samaritans",
    "bigc", "animuz", "muzear", "tranzy", "eugen ionescu", "ionescu",
    "kogălniceanu", "kogalniceanu", "procopiu", "cantacuzino", "dragomirna",
    "van duong", "pennazio", "podopleanu", "podoleanu", "florescu", "mocan",
    "aviva shemer", "haifa", "israel", "chișinău", "chisinau", "vietnam",
    "ukrainian", "romanian", "moldova", "moldovei", "balkans", "balkan",
]


def is_allowlisted(title: str) -> bool:
    low = title.lower()
    # strip allowlisted terms and see if RO patterns remain
    scrubbed = low
    for term in ALLOWLIST_SUBSTRINGS:
        scrubbed = scrubbed.replace(term, "")
    return not RO_WORDS.search(scrubbed) and not any(c in scrubbed for c in RO_CHARS)


def audit():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    titles = [(e["year"], e["id"], e["title"]) for e in data["exhibitions"]]
    issues = []

    for year, eid, title in titles:
        reasons = []
        scrubbed = title
        for term in ALLOWLIST_SUBSTRINGS:
            scrubbed = re.sub(re.escape(term), "", scrubbed, flags=re.I)

        if any(c in scrubbed for c in RO_CHARS):
            reasons.append("RO-diacritics")
        if RO_WORDS.search(scrubbed):
            reasons.append("RO-words")
        if BAD_PATTERNS.search(title):
            reasons.append("bad-pattern")
        if re.search(r"\b(from|of|at|and)\s+(from|of|at|and)\b", title, re.I):
            reasons.append("double-connector")

        if reasons and not is_allowlisted(title):
            issues.append({"year": year, "id": eid, "title": title, "reasons": reasons})

    print(f"Total titles: {len(titles)}")
    print(f"Flagged (needs review): {len(issues)}")
    print(f"Clean or allowlisted: {len(titles) - len(issues)}")
    print()
    for item in sorted(issues, key=lambda x: (x["year"], x["title"])):
        r = ", ".join(item["reasons"])
        print(f"[{item['year']}] ({r})")
        print(f"  {item['title']}")
        print()

    return issues


if __name__ == "__main__":
    audit()
