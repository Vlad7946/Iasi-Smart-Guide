"""
Shared interest/topic matching for exhibitions (profile recommendations).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# Thematic topics (ids) — labels shown in UI; interest_ids used for profile matching
EXHIBITION_TOPICS: list[dict[str, Any]] = [
    {"id": "roman_empire", "label": "Roman Empire", "interest_ids": ["roman_empire", "archaeology", "history"]},
    {"id": "archaeology", "label": "Archaeology", "interest_ids": ["archaeology", "history"]},
    {"id": "great_union", "label": "Great Union & Nation", "interest_ids": ["great_union", "modern_history", "history"]},
    {"id": "medieval", "label": "Medieval Period", "interest_ids": ["medieval", "history"]},
    {"id": "world_wars", "label": "World Wars", "interest_ids": ["world_wars", "military", "history"]},
    {"id": "military", "label": "Military History", "interest_ids": ["military", "history"]},
    {"id": "art", "label": "Art", "interest_ids": ["art", "painting", "sculpture"]},
    {"id": "science", "label": "Science & Technology", "interest_ids": ["science", "engineering", "education"]},
    {"id": "ethnography", "label": "Ethnography & Traditions", "interest_ids": ["ethnography", "crafts", "fashion"]},
    {"id": "architecture", "label": "Architecture", "interest_ids": ["architecture", "history"]},
    {"id": "photography", "label": "Photography", "interest_ids": ["photography", "art"]},
    {"id": "music", "label": "Music & Performing Arts", "interest_ids": ["music", "dance"]},
    {"id": "religion", "label": "Religion & Sacred Art", "interest_ids": ["religion", "art"]},
    {"id": "jewelry", "label": "Jewelry & Metalwork", "interest_ids": ["jewelry", "art", "history"]},
    {"id": "ceramics", "label": "Ceramics & Pottery", "interest_ids": ["ceramics", "art", "history"]},
    {"id": "folklore", "label": "Folklore & Legends", "interest_ids": ["folklore", "ethnography"]},
    {"id": "city_iasi", "label": "City of Iași", "interest_ids": ["city_iasi", "architecture", "history"]},
    {"id": "conservation", "label": "Conservation & Restoration", "interest_ids": ["conservation", "art"]},
    {"id": "cinema", "label": "Cinema & Media", "interest_ids": ["cinema", "art"]},
    {"id": "contemporary", "label": "Contemporary Culture", "interest_ids": ["contemporary", "art"]},
    {"id": "family", "label": "Family & Kids", "interest_ids": ["family", "education"]},
    {"id": "accessibility", "label": "Accessibility", "interest_ids": ["accessibility"]},
    {"id": "horology", "label": "Clocks & Horology", "interest_ids": ["horology", "science"]},
    {"id": "modern_history", "label": "Modern History", "interest_ids": ["modern_history", "history"]},
    {"id": "history", "label": "History", "interest_ids": ["history"]},
]

TOPIC_BY_ID = {t["id"]: t for t in EXHIBITION_TOPICS}

# Longest phrases first — (normalized phrase, topic_id)
TOPIC_PHRASE_RULES: list[tuple[str, str]] = [
    ("imperiul roman tehnologia invingatorilor", "roman_empire"),
    ("imperiul roman", "roman_empire"),
    ("roman empire technology of the conquerors", "roman_empire"),
    ("roman empire", "roman_empire"),
    ("ceramici imperiale romane", "roman_empire"),
    ("roman imperial ceramics", "roman_empire"),
    ("barbosi plate", "roman_empire"),
    ("tava de la barbosi", "roman_empire"),
    ("aurul si argintul antic", "roman_empire"),
    ("ancient gold and silver of romania", "roman_empire"),
    ("imperial roman", "roman_empire"),
    ("legionary", "roman_empire"),
    ("dacian", "roman_empire"),
    ("great union", "great_union"),
    ("marea unire", "great_union"),
    ("first world war", "world_wars"),
    ("razboi mondial", "world_wars"),
    ("great war", "world_wars"),
    ("brancusi", "art"),
    ("brancuși", "art"),
    ("naive art", "art"),
    ("arta naiva", "art"),
    ("cucuteni", "archaeology"),
    ("arheolog", "archaeology"),
    ("archaeolog", "archaeology"),
    ("etnograf", "ethnography"),
    ("ethnograph", "ethnography"),
    ("procopiu", "science"),
    ("laborator", "science"),
    ("interactive science", "science"),
    ("palatul culturii", "city_iasi"),
    ("palace of culture", "city_iasi"),
    ("restaurare", "conservation"),
    ("restoration", "conservation"),
    ("conservare", "conservation"),
    ("fotografie", "photography"),
    ("photography", "photography"),
    ("orchestra", "music"),
    ("concert", "music"),
    ("recital", "music"),
    ("icoane", "religion"),
    ("sacred", "religion"),
    ("medieval", "medieval"),
    ("evul mediu", "medieval"),
]

# Strong thematic link → primary interest (profile priority)
PRIMARY_INTEREST_PHRASES: list[tuple[str, str]] = [
    ("imperiul roman tehnologia invingatorilor", "roman_empire"),
    ("imperiul roman", "roman_empire"),
    ("roman empire technology of the conquerors", "roman_empire"),
    ("roman empire", "roman_empire"),
    ("ceramici imperiale romane", "roman_empire"),
    ("roman imperial ceramics", "roman_empire"),
    ("barbosi plate", "roman_empire"),
    ("tava de la barbosi", "roman_empire"),
    ("aurul si argintul antic", "roman_empire"),
    ("ancient gold and silver of romania", "roman_empire"),
]

# If blob matches these, do not tag roman_empire from weak keywords alone
ROMAN_EMPIRE_BLOCK_IF_ONLY = re.compile(
    r"\b(romanian|romania|romaneasca|romanesti|creative week|sculptors month)\b"
)

INTEREST_KEYWORD_GUARDS: dict[str, re.Pattern] = {
    "roman_empire": ROMAN_EMPIRE_BLOCK_IF_ONLY,
}


def normalize_text(text: str) -> str:
    text = (text or "").lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return "".join(c if c.isalnum() or c.isspace() else " " for c in text)


def keyword_in_blob(keyword: str, blob: str) -> bool:
    """Word-boundary match; multi-word phrases match as substring."""
    nkw = normalize_text(keyword).strip()
    if not nkw:
        return False
    if " " in nkw:
        return nkw in blob
    return re.search(rf"\b{re.escape(nkw)}\b", blob) is not None


def infer_topic_ids(text: str) -> list[str]:
    blob = normalize_text(text)
    found: list[str] = []
    seen: set[str] = set()
    for phrase, topic_id in TOPIC_PHRASE_RULES:
        if topic_id in seen:
            continue
        if phrase in blob:
            seen.add(topic_id)
            found.append(topic_id)
    return found


def infer_primary_interests(text: str) -> list[str]:
    blob = normalize_text(text)
    found: list[str] = []
    seen: set[str] = set()
    for phrase, iid in PRIMARY_INTEREST_PHRASES:
        if iid in seen:
            continue
        if phrase in blob:
            seen.add(iid)
            found.append(iid)
    return found


def topic_labels(topic_ids: list[str]) -> list[str]:
    return [TOPIC_BY_ID[tid]["label"] for tid in topic_ids if tid in TOPIC_BY_ID]


def interests_from_topics(topic_ids: list[str], config: dict) -> list[str]:
    valid = {i["id"] for i in config.get("interests", [])}
    result: list[str] = []
    seen: set[str] = set()
    for tid in topic_ids:
        topic = TOPIC_BY_ID.get(tid)
        if not topic:
            continue
        for iid in topic.get("interest_ids") or []:
            if iid in valid and iid not in seen:
                seen.add(iid)
                result.append(iid)
    return result


def infer_exhibition_interests(
    text: str,
    category: str,
    config: dict,
    topic_ids: list[str] | None = None,
) -> list[str]:
    topic_ids = topic_ids if topic_ids is not None else infer_topic_ids(text)
    blob = normalize_text(text)
    matched = interests_from_topics(topic_ids, config)
    seen = set(matched)

    for interest in config.get("interests", []):
        iid = interest["id"]
        if iid in seen:
            continue
        guard = INTEREST_KEYWORD_GUARDS.get(iid)
        if guard and guard.search(blob) and iid == "roman_empire":
            if not any(tid == "roman_empire" for tid in topic_ids):
                continue
        score = 0
        if iid == category:
            score += 3
        if category in (interest.get("categories") or []):
            score += 2
        for kw in interest.get("keywords") or []:
            if keyword_in_blob(kw, blob):
                score += 2
        if score >= 4:
            seen.add(iid)
            matched.append(iid)

    if category in {i["id"] for i in config.get("interests", [])} and category not in seen:
        matched.insert(0, category)
    return matched[:8]


def exhibition_match_tags(exhibition: dict) -> list[str]:
    tags = list(exhibition.get("tags") or [])
    for iid in exhibition.get("interests") or []:
        if iid not in tags:
            tags.append(iid)
    for tid in exhibition.get("topic_ids") or []:
        if tid not in tags:
            tags.append(tid)
    return tags


def _direct_interest_score(
    iid: str,
    exhibition: dict,
    topic_ids: set[str],
    tags: set[str],
    primary: set[str],
    interest_ids: set[str],
    blob: str,
    interest: dict,
) -> int:
    """Points from a clear thematic link to this interest (not generic category)."""
    guard = INTEREST_KEYWORD_GUARDS.get(iid)
    if guard and guard.search(blob) and iid not in topic_ids and iid not in primary:
        return 0

    score = 0
    if iid in primary:
        score += 22
    elif iid in topic_ids:
        score += 14
    elif iid in tags and iid in interest_ids:
        score += 10
    elif iid in tags:
        score += 4

    for kw in interest.get("keywords") or []:
        if keyword_in_blob(kw, blob):
            score += 2
    return score


def score_exhibition(exhibition: dict, interest_defs: list[dict]) -> int:
    if not interest_defs:
        return 0

    selected = {i["id"] for i in interest_defs}
    topic_ids = set(exhibition.get("topic_ids") or [])
    tags = set(exhibition_match_tags(exhibition))
    primary = set(exhibition.get("primary_interests") or [])
    blob = normalize_text(
        " ".join(
            [
                exhibition.get("title", ""),
                exhibition.get("short_description", ""),
                exhibition.get("museum", ""),
                exhibition.get("category", ""),
                " ".join(exhibition.get("topics") or []),
                " ".join(exhibition.get("topic_ids") or []),
            ]
        )
    )

    interest_ids = set(exhibition.get("interests") or [])
    score = 0
    direct_best = 0
    for interest in interest_defs:
        iid = interest["id"]
        direct = _direct_interest_score(
            iid, exhibition, topic_ids, tags, primary, interest_ids, blob, interest
        )
        direct_best = max(direct_best, direct)
        score += direct
        if exhibition.get("category") in (interest.get("categories") or []):
            score += 1

    if direct_best < 8:
        return 0

    if score > 0:
        if exhibition.get("status") == "current":
            score += 5
        elif exhibition.get("status") == "future":
            score += 2
        elif exhibition.get("status") == "past" and score >= 12:
            score += 1

    return score


def _exhibition_blob(exhibition: dict) -> str:
    return normalize_text(
        " ".join(
            [
                exhibition.get("title", ""),
                exhibition.get("short_description", ""),
                exhibition.get("museum", ""),
                exhibition.get("category", ""),
                " ".join(exhibition.get("topics") or []),
                " ".join(exhibition.get("topic_ids") or []),
            ]
        )
    )


def score_exhibition_for_interest(exhibition: dict, interest: dict) -> int:
    """Score an exhibition against a single profile interest."""
    topic_ids = set(exhibition.get("topic_ids") or [])
    tags = set(exhibition_match_tags(exhibition))
    primary = set(exhibition.get("primary_interests") or [])
    interest_ids = set(exhibition.get("interests") or [])
    blob = _exhibition_blob(exhibition)
    iid = interest["id"]
    direct = _direct_interest_score(
        iid, exhibition, topic_ids, tags, primary, interest_ids, blob, interest
    )
    if direct < 8:
        return 0
    if exhibition.get("status") == "current":
        direct += 5
    elif exhibition.get("status") == "future":
        direct += 2
    elif exhibition.get("status") == "past":
        direct += 1
    return direct


def recommendation_target(max_items: int, num_interests: int) -> int:
    """At least one slot per selected interest when the visitor chose several."""
    if num_interests <= 1:
        return max_items
    return min(12, max(max_items, num_interests))


def match_reason_exhibition(item: dict, interest_defs: list[dict]) -> str:
    matched: list[str] = []
    topic_ids = set(item.get("topic_ids") or [])
    primary = set(item.get("primary_interests") or [])
    tags = set(exhibition_match_tags(item))

    for interest in interest_defs:
        iid = interest["id"]
        label = interest.get("label", iid)
        if iid in primary or iid in topic_ids:
            matched.append(label)
        elif iid in tags:
            matched.append(label)

    unique = list(dict.fromkeys(matched))
    if unique:
        return f"Matched for: {', '.join(unique)}"
    return "Recommended based on your profile"


def _pick_exhibitions_flat(
    exhibitions: list[dict],
    interest_defs: list[dict],
    max_items: int,
) -> list[dict]:
    scored = [
        {"item": e, "score": score_exhibition(e, interest_defs)}
        for e in exhibitions
    ]
    scored = [s for s in scored if s["score"] > 0]
    scored.sort(
        key=lambda x: (
            -x["score"],
            x["item"].get("status") != "current",
            x["item"].get("status") != "future",
        )
    )

    current = [s for s in scored if s["item"].get("status") in ("current", "future")]
    past_strong = [s for s in scored if s["item"].get("status") == "past" and s["score"] >= 12]
    pool = current + [p for p in past_strong if p not in current]
    if not pool:
        pool = scored

    results: list[dict] = []
    for entry in pool:
        item = dict(entry["item"])
        item["matchReason"] = match_reason_exhibition(item, interest_defs)
        results.append(item)
        if len(results) >= max_items:
            break
    return results


def pick_exhibitions(
    exhibitions: list[dict],
    interest_defs: list[dict],
    max_items: int,
) -> list[dict]:
    if len(interest_defs) <= 1:
        return _pick_exhibitions_flat(exhibitions, interest_defs, max_items)

    target = recommendation_target(max_items, len(interest_defs))
    used_ids: set[str] = set()
    results: list[dict] = []

    # Round 1: best match per selected interest (covers past archive when no current show)
    per_interest: list[tuple[int, bool, dict, dict]] = []
    for interest in interest_defs:
        best_score = 0
        best_ex: dict | None = None
        for ex in exhibitions:
            ex_id = ex.get("id") or ""
            if ex_id in used_ids:
                continue
            sc = score_exhibition_for_interest(ex, interest)
            if sc > best_score:
                best_score = sc
                best_ex = ex
        if best_ex is not None:
            is_current = best_ex.get("status") in ("current", "future")
            per_interest.append((best_score, is_current, best_ex, interest))

    per_interest.sort(key=lambda x: (-int(x[1]), -x[0]))
    for _, _, ex, _interest in per_interest:
        ex_id = ex.get("id") or ""
        if ex_id in used_ids:
            continue
        used_ids.add(ex_id)
        item = dict(ex)
        item["matchReason"] = match_reason_exhibition(item, interest_defs)
        results.append(item)

    # Round 2: fill with strongest overall matches across all interests
    if len(results) < target:
        scored = [
            {"item": e, "score": score_exhibition(e, interest_defs)}
            for e in exhibitions
            if (e.get("id") or "") not in used_ids
        ]
        scored = [s for s in scored if s["score"] > 0]
        scored.sort(
            key=lambda x: (
                -x["score"],
                x["item"].get("status") != "current",
                x["item"].get("status") != "future",
            )
        )
        for entry in scored:
            ex_id = entry["item"].get("id") or ""
            if ex_id in used_ids:
                continue
            used_ids.add(ex_id)
            item = dict(entry["item"])
            item["matchReason"] = match_reason_exhibition(item, interest_defs)
            results.append(item)
            if len(results) >= target:
                break

    return results[:target]
