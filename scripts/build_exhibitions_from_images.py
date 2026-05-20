#!/usr/bin/env python3
"""
Build exhibitions_data.json from static/images3 posters.
Filenames: "YYYY [future|past] Title.ext" — year for timeline; English titles;
interests/topics linked to interests_config.json (profile page).
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_SCRIPTS))
sys.path.insert(0, str(ROOT))

from exhibition_ticketing import (
    TEMPORARY_EXHIBITION_TICKET_INFO,
    is_palace_museum_exhibition,
    temporary_exhibition_ticket_for_exhibition,
)
from interest_matching import (
    infer_exhibition_interests,
    infer_primary_interests,
    infer_topic_ids,
    topic_labels,
)
IMAGES_DIR = ROOT / "static" / "images3"
INTERESTS_CONFIG = ROOT / "interests_config.json"
OUTPUT = ROOT / "exhibitions_data.json"
REFERENCE_TODAY = date.today()

from exhibition_titles_en import TITLES_BY_FILENAME

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# Legacy Romanian spelling (comma below) -> standard
RO_CHAR_MAP = str.maketrans({
    "ş": "ș",
    "ţ": "ț",
    "ã": "ă",
    "þ": "ț",
})

IMAGES3_FILENAME_RE = re.compile(
    r"^(20\d{2})\s+(?:(future|past)\s+)?(.+)$",
    re.IGNORECASE,
)

ROMANIAN_TITLE_PREFIXES = [
    r"^expozi[tțț]ia\s+",
    r"^expozi[tțț]ie[-\s]+",
    r"^expozitie[-\s]+",
    r"^expozitia\s+",
    r"^exhibition\s+",
    r"^expo[-\s]+",
    r"^manifestarea\s+",
    r"^festival(de)?\s+",
    r"^salonul\s+",
    r"^vernisajul\s+",
]

# Longest phrases first
PHRASE_REPLACEMENTS = [
    ("Expozitia Underground Iasi - Istorii redescoperite la Palatul Culturii", "Underground Iași — Rediscovered Histories at the Palace of Culture"),
    ("Expozitia Grindare, paretare, scoarte. Povesti tesute", "Grinding, Carding, Spinning — Woven Stories"),
    ("Expozitia ocupatii traditionale Agricultura", "Traditional Occupations — Agriculture"),
    ("Piese de excepție din colecțiile Muzeului de Istorie a Moldovei", "Exceptional Pieces from the Museum of Moldavian History Collections"),
    ("Piese de exceptie din colectiile muzeului de istorie a moldovei", "Exceptional Pieces from the Museum of Moldavian History Collections"),
    ("Palatul din inima Iasului. Reperele unui secol", "The Palace in the Heart of Iași — Landmarks of a Century"),
    ("Descoperiri de exceptie la Dobrovat", "Exceptional Discoveries at Dobrovat"),
    ("Zilele Muzeului Stiintei si Tehnicii Stefan Procopiu", "Ștefan Procopiu Science Museum Days"),
    ("Saloanele Moldovei", "Moldova Salons"),
    ("In memoriam Nicolae Costachescu", "In Memoriam Nicolae Costachescu"),
    ("Armata română în Războiul cel Mare", "The Romanian Army in the Great War"),
    ("Armata romana in Razboiul cel Mare", "The Romanian Army in the Great War"),
    ("Curtea Domnească din Iași o istorie redescoperită", "The Princely Court of Iași — A Rediscovered History"),
    ("Curtea Domneasca din Iasi o istorie redescoperita", "The Princely Court of Iași — A Rediscovered History"),
    ("Aurul si Argintul Antic al Romaniei", "The Ancient Gold and Silver of Romania"),
    ("Arta si ceremonial la mesele regale", "Art and Ceremony at Royal Tables"),
    ("EX-LIBRIS CONSTANTIN BRÂNCUŞI si Imago mundi", "EX-LIBRIS Constantin Brâncuși and Imago Mundi"),
    ("EX-LIBRIS CONSTANTIN BRANCUSI si Imago mundi", "EX-LIBRIS Constantin Brâncuși and Imago Mundi"),
    ("Regele Mihai. O copilarie fericita", "King Michael — A Happy Childhood"),
    ("Eroul Necunoscut. Simbol al Eroismului Național", "The Unknown Soldier — Symbol of National Heroism"),
    ("Minoritatea germană din România", "The German Minority in Romania"),
    ("Instrumente de muzică mecanică", "Mechanical Musical Instruments"),
    ("Expoziția de știință interactivă Laborator", "Laboratory — Interactive Science Exhibition"),
    ("Expozitia de stiinta interactiva Laborator", "Laboratory — Interactive Science Exhibition"),
    ("Muzeul de Istorie a Moldovei", "Museum of Moldavian History"),
    ("Muzeul de Artă", "Art Museum"),
    ("Muzeul de Arta", "Art Museum"),
    ("Palatul Culturii", "Palace of Culture"),
    ("Expoziție-eveniment la Palatul Culturii din Iași Aurul și Argintul Antic al României", "The Ancient Gold and Silver of Romania"),
    ("Expoziție-eveniment la Palatul Culturii din Iaşi Aurul şi Argintul Antic al României", "The Ancient Gold and Silver of Romania"),
    ("Expoziția Restituirea valorilor patrimoniului cultural național prin conservare – restaurare", "Restitution of National Cultural Heritage through Conservation and Restoration"),
    ("Expoziția Restituirea valorilor patrimoniului cultural național prin conservare - restaurare", "Restitution of National Cultural Heritage through Conservation and Restoration"),
    ("Expoziția Minoritatea germană din România. Istorie și prezent într-o Europă unită", "The German Minority in Romania — History and Present in a United Europe"),
    ("Samaritenii din Markowa", "The Samaritans of Markowa"),
    ("Expoziție de fotografie Regele Mihai. O copilărie fericită", "King Michael — A Happy Childhood (Photography)"),
    ("Expoziție de schițe, desene și fotoreportaje Polska. Arhitectura", "Polska — Architecture (Sketches, Drawings and Photo Reports)"),
    ("Expoziție-concurs Feerie de Crăciun 2016 Regulament de participare", "Christmas Magic 2016 — Participation Contest"),
    ("Instrumente de muzică mecanică în colecțiile Muzeului Științei și Tehnicii Ștefan Procopiu", "Mechanical Musical Instruments in the Ștefan Procopiu Museum Collections"),
    ("Camera Colecționarului Expoziția Valori ale artei românești în colecții particulare", "Collector's Chamber — Romanian Art in Private Collections"),
    ("Psaltirea de la Dragomirna, mărturie a artei creștine", "The Dragomirna Psalter — Witness to Christian Art"),
    ("O prezentare inedită a iei românești, la Palatul Culturii din Iași", "A Unique Presentation of the Romanian Ia Blouse"),
    ("Omul mulțime - prima expoziție în România a artiștilor Lolo & Sosaku", "The Crowd — First Exhibition in Romania by Lolo & Sosaku"),
    ("Iașii în Primul Război Mondial (1916-1918)", "Iași in the First World War (1916–1918)"),
    ("Laborator - Expoziție de știință interactivă pentru copiii între 6 și 14 ani", "Laboratory — Interactive Science for Children Aged 6–14"),
    ("Manifestarea interactivă Ouă încondeiate", "Decorated Easter Eggs — Interactive Event"),
    ("G.M. Cantacuzino și Ilinca Cantacuzino - Întâlnirea peste timp a două generații în punctul fix al lumii rotitoare", "G.M. Cantacuzino and Ilinca Cantacuzino — Two Generations Meet"),
    ("Expoziția națională de artă naivă Saloanele Moldovei - Ediția a XXVI-a", "National Naive Art Exhibition — Salons of Moldova XXVI"),
    ("Expoziția națională Prezervarea obiectelor de muzeu și istoria lor", "Preserving Museum Objects and Their History"),
    ("Expoziția internațională Mașinile lui Leonardo da Vinci", "Leonardo da Vinci's Machines — International Exhibition"),
    ("Expoziția internațională Instrumente medievale de tortură", "Medieval Instruments of Torture — International Exhibition"),
    ("Expoziția documentară Arhitectura Sacră", "Sacred Architecture — Documentary Exhibition"),
    ("Expoziția Cucuteni o incursiune în universul unei mari civilizații preistorice", "Cucuteni — A Great Prehistoric Civilization"),
    ("Expoziția Bienalei Internaționale de Gravură Contemporană - BIGC, ediția a II-a, NE, Iași 2017", "International Contemporary Engraving Biennial BIGC — Edition II, NE Iași 2017"),
    ("Expoziția de pictură Van Duong Thanh A Sense of Vietnam", "Van Duong Thanh — A Sense of Vietnam"),
    ("Expoziția Marc Chagall - Poezia culorilor", "Marc Chagall — The Poetry of Colors"),
    ("Expoziție de sculptură Liviu Mocan Cartea care te citește", "Liviu Mocan — The Book That Reads You (Sculpture)"),
    ("Expoziția de fotografie Satul vasluian - tradiție și actualitate", "The Vaslui Village — Tradition and Present (Photography)"),
    ("Expoziția de grafică ISTORIA", "ISTORIA — Graphics Exhibition"),
    ("Expoziția de știință interactivă Laborator 2.0", "Laboratory 2.0 — Interactive Science Exhibition"),
    ("Expoziția DONAȚII DONATORI (2 - 13 octombrie 2018)", "Donations and Donors (2–13 October 2018)"),
    ("Expoziția personală AVIVA SHEMER HAIFA - ISRAEL", "AVIVA SHEMER — Haifa, Israel (Solo Exhibition)"),
    ("Expoziția Zestrea satului bănățean - colecția etnografică Marius Matei", "Banat Village Dowry — Marius Matei Ethnographic Collection"),
    ("Expoziție de fotografie și lansare de carte Există Viață după Cancer", "Life After Cancer — Photography and Book Launch"),
    ("EXPRESII PERSONALE Maestrul Adrian Podoleanu și discipolii săi", "Personal Expressions — Master Adrian Podoleanu and Disciples"),
    ("Salonul Internațional de Artă Naivă, ediția a XIV-a", "International Naive Art Salon — XIV Edition"),
    ("Expoziția Aviația militară la Iași (1916 - 1945)", "Military Aviation in Iași (1916–1945)"),
    ("Expoziția Artă și ceremonial la mesele regale", "Art and Ceremony at Royal Tables"),
    ("Expoziția Eroul Necunoscut. Simbol al Eroismului Național", "The Unknown Soldier — Symbol of National Heroism"),
    ("Istorie", "History"),
    ("istorie", "history"),
    ("Artă", "Art"),
    ("Arta", "Art"),
    ("pictură", "painting"),
    ("pictura", "painting"),
    ("sculptură", "sculpture"),
    ("sculptura", "sculpture"),
    ("grafică", "graphics"),
    ("grafica", "graphics"),
    ("arhitectură", "architecture"),
    ("arhitectura", "architecture"),
    ("restaurare", "restoration"),
    ("etnografic", "ethnographic"),
    ("știință", "science"),
    ("stiinta", "science"),
    ("război", "war"),
    ("razboi", "war"),
    ("copilărie", "childhood"),
    ("copilarie", "childhood"),
    ("patrimoniu", "heritage"),
    ("colecții", "collections"),
    ("colectii", "collections"),
    ("Iași", "Iași"),
    ("Iasi", "Iași"),
    ("românească", "Romanian"),
    ("romanesti", "Romanian"),
    ("internațională", "International"),
    ("internationala", "International"),
    ("națională", "National"),
    ("nationala", "National"),
    ("bienala", "Biennial"),
    ("simpozion", "Symposium"),
    ("fotografie", "photography"),
    ("expoziție de fotografie", "photography exhibition"),
]

WORD_REPLACEMENTS = {
    "de": "of",
    "la": "at",
    "si": "and",
    "și": "and",
    "cu": "with",
    "din": "from",
    "pentru": "for",
    "în": "in",
    "in": "in",
    "ediția": "edition",
    "editia": "edition",
}

MUSEUM_KEYWORDS = [
    (("tehnic", "procopiu", "stiint", "science", "fizic", "planet", "laborator"), "Ștefan Procopiu Science and Technical Museum"),
    (("etno", "cucuteni", "tesut", "folclor", "traditional", "textile"), "Ethnographic Museum of Moldavia"),
    (("istorie", "razboi", "armeni", "arheolog", "roman", "domneasc", "contas", "kog", "military"), "Museum of Moldavian History"),
    (("arta", "pictur", "sculptur", "grafic", "naiv", "brancusi", "brâncuși", "cantor", "florescu"), "Art Museum"),
    (("arhitect", "urban", "polska"), "Museum of Moldavian History — Architecture"),
]

CATEGORY_KEYWORDS = [
    (("tehnic", "stiint", "procopiu", "animamuse", "muzear", "laborator", "interactive"), "science"),
    (("etno", "cucuteni", "folclor", "tesut", "ethnograph"), "ethnography"),
    (("arta", "pictur", "sculptur", "grafic", "naiv", "painting"), "art"),
    (("istorie", "razboi", "arheolog", "memorial", "war", "military"), "history"),
    (("arhitect", "urban"), "architecture"),
]

# Filename in images3 -> curated fields
MANUAL_OVERRIDES: dict[str, dict] = {
    "2026 future in memoriam nicolae costachescu-150 years from birth.jpeg": {
        "title": "In Memoriam Nicolae Costachescu — 150 Years Since Birth",
        "status": "current",
        "museum": "Museum of Moldavian History",
        "category": "history",
        "interests": ["history", "modern_history", "city_iasi"],
    },
    "2026 future black space of light exhibition signed by Leontin Paun.jpeg": {
        "title": "Black Space of Light — Leontin Paun",
        "status": "current",
        "museum": "Art Museum",
        "category": "art",
    },
    "2026 past child's head constantin brancusi.jpeg": {
        "title": "Child's Head — Constantin Brâncuși",
        "status": "past",
        "museum": "Art Museum",
        "category": "art",
    },
    "2026 past International Exhibition of Naive Art Salons of Moldova (XXXV) at the Palace of Culture.jpg": {
        "title": "International Exhibition of Naive Art — Salons of Moldova (XXXV)",
        "status": "past",
        "museum": "Art Museum",
        "category": "art",
    },
    "2022 Expoziția Imperiul Roman – Tehnologia Învingătorilor prezentată la Palatul Culturii din Iași.jpg": {
        "title": "The Roman Empire — Technology of the Conquerors",
        "status": "past",
        "museum": "Museum of Moldavian History",
        "category": "history",
        "topic_ids": ["roman_empire", "history", "city_iasi"],
        "primary_interests": ["roman_empire"],
        "interests": ["roman_empire", "archaeology", "history", "city_iasi"],
    },
    "2023 Tava de la Barboși, o capodoperă a ceramicii imperiale romane.jpg": {
        "title": "The Barboși Plate — Masterpiece of Roman Imperial Ceramics",
        "status": "past",
        "museum": "Museum of Moldavian History",
        "category": "history",
        "topic_ids": ["roman_empire", "ceramics", "history", "city_iasi"],
        "primary_interests": ["roman_empire"],
        "interests": ["roman_empire", "ceramics", "archaeology", "history", "city_iasi"],
    },
    "2016 Expoziţie-eveniment la Palatul Culturii din Iaşi Aurul şi Argintul Antic al României.jpg": {
        "title": "The Ancient Gold and Silver of Romania",
        "status": "past",
        "museum": "Museum of Moldavian History",
        "category": "history",
        "topic_ids": ["roman_empire", "archaeology", "jewelry", "history"],
        "primary_interests": ["roman_empire"],
        "interests": ["roman_empire", "archaeology", "jewelry", "numismatics", "history"],
    },
}


def normalize_ro_chars(text: str) -> str:
    return text.translate(RO_CHAR_MAP)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:90] or "exhibition"


def normalize_text(text: str) -> str:
    text = (text or "").lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return "".join(c if c.isalnum() or c.isspace() else " " for c in text)


def parse_images3_stem(stem: str) -> tuple[int | None, str | None, str]:
    """Return (year, status_hint future|past|None, raw_title)."""
    m = IMAGES3_FILENAME_RE.match(stem.strip())
    if m:
        year = int(m.group(1))
        hint = m.group(2).lower() if m.group(2) else None
        return year, hint, m.group(3).strip()
    years = [int(y) for y in re.findall(r"(?<!\d)(20\d{2})(?!\d)", stem)]
    if years:
        return max(years), None, stem
    return None, None, stem


def strip_romanian_prefixes(text: str) -> str:
    out = text.strip()
    for _ in range(4):
        changed = False
        for pat in ROMANIAN_TITLE_PREFIXES:
            new = re.sub(pat, "", out, flags=re.IGNORECASE)
            if new != out:
                out = new.strip()
                changed = True
        if not changed:
            break
    return out.strip(" .,-")


def apply_phrase_replacements(text: str) -> str:
    out = text
    for ro, en in PHRASE_REPLACEMENTS:
        out = re.sub(re.escape(ro), en, out, flags=re.IGNORECASE)
    return out


def title_case_en(text: str) -> str:
    words = text.split()
    result = []
    skip_lower = {"of", "at", "and", "with", "from", "for", "in", "on", "the", "a", "an", "to"}
    for i, w in enumerate(words):
        low = w.lower()
        if i > 0 and low in skip_lower:
            result.append(low)
        elif w.isupper() and len(w) <= 5:
            result.append(w)
        else:
            result.append(w[:1].upper() + w[1:] if w else w)
    return " ".join(result)


def raw_title_to_english(raw: str) -> str:
    raw = normalize_ro_chars(raw)
    # Full-title phrase match before stripping prefixes
    normalized_raw = re.sub(r"\s+", " ", raw).strip()
    for ro, en in PHRASE_REPLACEMENTS:
        if len(ro) < 20:
            continue
        if normalize_ro_chars(ro).lower() in normalized_raw.lower():
            return title_case_en(en) if en else title_case_en(strip_romanian_prefixes(normalized_raw))

    cleaned = strip_romanian_prefixes(raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        cleaned = raw
    titled = apply_phrase_replacements(cleaned)
    parts = []
    for word in titled.split():
        parts.append(WORD_REPLACEMENTS.get(word.lower(), word))
    titled = re.sub(r"\s+", " ", " ".join(parts)).strip()
    if not titled:
        titled = "Temporary Exhibition"
    return title_case_en(titled)


def infer_museum(text: str) -> str:
    low = text.lower()
    for keys, museum in MUSEUM_KEYWORDS:
        if any(k in low for k in keys):
            return museum
    return "Palace of Culture Iași"


def infer_category(text: str) -> str:
    low = text.lower()
    for keys, cat in CATEGORY_KEYWORDS:
        if any(k in low for k in keys):
            return cat
    return "culture"




def compute_status(status_hint: str | None, year: int) -> str:
    if status_hint == "future":
        return "current"
    if status_hint == "past":
        return "past"
    if year < REFERENCE_TODAY.year:
        return "past"
    return "current"


def build_description(
    title: str,
    museum: str,
    status: str,
    year: int,
    topics: list[str],
) -> str:
    period = str(year)
    topics_bit = ""
    if topics:
        topics_bit = f" Topics: {', '.join(topics[:5])}."
    return (
        f"{title} — temporary exhibition at the {museum}, Palace of Culture Iași ({period}). "
        f"Status in the program archive: {status}.{topics_bit} "
        f"Ask the assistant for themes, highlights, and how to combine this visit with other museums in the complex."
    )


def load_interests_config() -> dict:
    with open(INTERESTS_CONFIG, encoding="utf-8") as f:
        return json.load(f)


def build_exhibition(filename: str, config: dict) -> dict:
    stem = Path(filename).stem
    image_url = f"/static/images3/{filename}"
    override = MANUAL_OVERRIDES.get(filename, {})

    year, status_hint, raw_title = parse_images3_stem(normalize_ro_chars(stem))
    title = override.get("title") or TITLES_BY_FILENAME.get(filename) or raw_title_to_english(raw_title)
    museum = infer_museum(normalize_ro_chars(raw_title) + " " + title)
    category = infer_category(normalize_ro_chars(raw_title) + " " + title)

    if not year:
        year = REFERENCE_TODAY.year

    museum = override.get("museum", museum)
    category = override.get("category", category)

    status = override.get("status") or compute_status(status_hint, year)

    text_blob = f"{title} {raw_title} {museum} {category}"
    topic_ids = override.get("topic_ids") or infer_topic_ids(text_blob)
    topics = override.get("topics") or topic_labels(topic_ids)
    primary_interests = override.get("primary_interests") or infer_primary_interests(text_blob)
    interests = override.get("interests") or infer_exhibition_interests(
        text_blob, category, config, topic_ids=topic_ids
    )
    tags = list(
        dict.fromkeys(
            [category, *topic_ids, *interests, *(override.get("tags") or [])]
        )
    )

    desc = override.get("short_description") or build_description(
        title, museum, status, year, topics
    )

    ex_id = slugify(f"{year}-{title}") or slugify(stem)

    record = {
        "id": ex_id,
        "title": title,
        "museum": museum,
        "category": category,
        "interests": interests,
        "topic_ids": topic_ids,
        "topics": topics,
        "primary_interests": primary_interests,
        "tags": tags,
        "status": status,
        "year": year,
        "short_description": desc,
        "description": desc,
        "location": "Palace of Culture, Iași",
        "source_url": override.get(
            "source_url", "https://palatulculturii.ro/expozitii-palatul-culturii/"
        ),
        "image_url": image_url,
    }
    if is_palace_museum_exhibition(museum):
        record.update(temporary_exhibition_ticket_for_exhibition())
    return record


def main() -> None:
    if not IMAGES_DIR.is_dir():
        raise SystemExit(f"Missing folder: {IMAGES_DIR}")

    config = load_interests_config()
    files = sorted(
        f.name
        for f in IMAGES_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS
    )

    exhibitions = [build_exhibition(name, config) for name in files]
    exhibitions.sort(
        key=lambda e: (e.get("year") or 0, e.get("title") or ""),
        reverse=True,
    )

    years_present = sorted({e["year"] for e in exhibitions if e.get("year")}, reverse=True)

    payload = {
        "exhibitions_info": {
            "name": "Temporary Exhibitions at Palace of Culture Iași",
            "official_name": "National Museum Complex of Moldavia — Exhibitions Program",
            "description": "Chronological archive of temporary exhibitions (2016–2026) for international visitors.",
            "website": "https://palatulculturii.ro/expozitii-palatul-culturii/",
            "contact_phone": "+40 232 275 979",
            "timeline_years": years_present or list(range(2026, 2015, -1)),
            "updated_at": REFERENCE_TODAY.isoformat(),
            "temporary_exhibition_ticket": TEMPORARY_EXHIBITION_TICKET_INFO,
        },
        "exhibitions": exhibitions,
    }

    OUTPUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(exhibitions)} exhibitions to {OUTPUT}")


if __name__ == "__main__":
    main()
