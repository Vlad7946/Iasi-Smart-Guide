"""
Contextual follow-up questions per guide and conversation topic.
Replaces generic closings like "Would you like to know anything else?"
"""

import re
from typing import Optional

# Trailing sentences to strip (generic closings from old prompts or the model)
_GENERIC_PATTERNS = [
    r"would you like to know anything else\??",
    r"is there anything else about our transport network\??",
    r"is there anything else (?:i can help you with|about)[^.?]*\??",
    r"anything else (?:i can help|you(?:'d| would) like to know)[^.?]*\??",
    r"let me know if you (?:need|want) anything else[^.?]*\??",
    r"do you have any other questions[^.?]*\??",
    r"can i help you with anything else\??",
    r"feel free to ask if you have more questions[^.?]*\??",
]

_GENERIC_RE = re.compile(
    r"(?:^|[.!?]\s*)(" + "|".join(_GENERIC_PATTERNS) + r")\s*$",
    re.IGNORECASE,
)


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _is_generic_follow_up(sentence: str) -> bool:
    s = sentence.strip().lower()
    if not s.endswith("?"):
        return False
    for pat in _GENERIC_PATTERNS:
        if re.search(pat, s, re.IGNORECASE):
            return True
    if "anything else" in s and len(s) < 120:
        return True
    return False


def strip_generic_follow_ups(text: str) -> str:
    """Remove generic closing questions from the end of an assistant reply."""
    result = (text or "").strip()
    if not result:
        return result

    for _ in range(3):
        m = _GENERIC_RE.search(result)
        if m:
            result = result[: m.start()].rstrip()
            continue
        sentences = _split_sentences(result)
        if sentences and _is_generic_follow_up(sentences[-1]):
            result = " ".join(sentences[:-1]).rstrip()
            continue
        break

    return result.rstrip()


# Keywords → topic (first match with score wins)
_TOPIC_KEYWORDS = {
    "palace": {
        "navigation": (
            "where", "how do i get", "direction", "find", "floor", "room",
            "way to", "locate", "go to", "which hall", "map",
        ),
        "food": (
            "food", "eat", "restaurant", "café", "cafe", "lunch", "traditional dish",
            "moldavian", "romanian cuisine", "pronunciation",
        ),
        "accessibility": (
            "wheelchair", "accessible", "elevator", "lift", "stairs", "mobility",
            "disability", "ramp",
        ),
        "tickets": (
            "ticket", "price", "cost", "admission", "fee", "pay", "free entry",
        ),
        "exhibits": (
            "exhibit", "museum", "collection", "painting", "artifact", "must-see",
            "gallery", "sculpture", "display",
        ),
        "hours": (
            "open", "close", "hours", "schedule", "when does", "opening",
        ),
        "culture": (
            "history", "tradition", "culture", "story", "built", "architecture",
        ),
    },
    "transport": {
        "route": (
            "tram", "bus", "line", "route", "stop", "station",
            "take me", "which number", "linia", "autobuz",
        ),
        "fare": (
            "ticket", "fare", "pass", "price", "pay", "monthly", "student pass",
            "kiosk", "validate",
        ),
        "schedule": (
            "schedule", "frequency", "first", "last", "departure", "arrival",
            "how often", "timetable", "hours",
        ),
        "transfer": (
            "transfer", "change", "connection", "switch", "interchange",
        ),
        "airport": ("airport", "aeroport", "flight", "otp"),
        "accessibility": (
            "wheelchair", "accessible", "low floor", "mobility", "elevator",
        ),
        "live": (
            "now", "running", "delay", "live", "gps", "vehicle", "right now",
        ),
    },
    "exhibitions": {
        "current": (
            "current", "now", "today", "this week", "ongoing", "on now",
        ),
        "past": ("past", "ended", "was", "last year", "already finished"),
        "future": ("future", "upcoming", "soon", "next month", "coming"),
        "recommend": (
            "best", "recommend", "suggest", "which should", "top", "pick",
        ),
        "planning": (
            "how long", "time", "plan", "fit", "afternoon", "morning", "visit",
        ),
        "location": (
            "where", "which museum", "floor", "wing", "hall", "located",
        ),
        "interests": (
            "art", "history", "science", "photography", "modern", "contemporary",
        ),
        "tickets": (
            "ticket", "price", "cost", "admission", "fee", "pay", "how much",
        ),
    },
}

_FOLLOW_UP_POOLS = {
    "palace": {
        "navigation": [
            "Would you like directions to another room or floor?",
            "Should I point you to the nearest restroom or information desk from here?",
            "Do you want a step-by-step route to a specific museum wing?",
        ],
        "food": [
            "Would you like a nearby café or a traditional dish to try after your visit?",
            "Should I explain another Moldavian specialty and how locals order it?",
            "Do you want tips on what to eat within walking distance of the palace?",
        ],
        "accessibility": [
            "Should I map an elevator-friendly route to your next stop?",
            "Would you like accessible entrances for another section of the palace?",
            "Do you need resting spots or quieter paths on the same floor?",
        ],
        "tickets": [
            "Would you like these ticket prices converted to USD, GBP, or another currency?",
            "Should I compare the single-museum ticket with the all-4-museums Palace pass in euros?",
            "Do you want to know which museums are included in a combined ticket?",
        ],
        "exhibits": [
            "Would you like two more must-see pieces in the same museum?",
            "Should I suggest an exhibit that matches your interests from your profile?",
            "Do you want a short themed tour (art, history, or science) inside the palace?",
        ],
        "hours": [
            "Would you like what is still open if you arrive in the next hour?",
            "Should I suggest the best order to visit rooms before closing time?",
            "Do you want opening hours for a specific museum inside the palace?",
        ],
        "culture": [
            "Would you like a quick story about another landmark in the same building?",
            "Should I connect this room to a local tradition or festival?",
            "Do you want to know who designed or restored this part of the palace?",
        ],
        "default": [
            "What would you like to explore next inside Palatul Culturii?",
            "Should I help you find a room, a museum, or something to eat nearby?",
            "Would you like must-see highlights tailored to how much time you have?",
        ],
    },
    "transport": {
        "route": [
            "Would you like an alternative line if this one is crowded?",
            "Should I list the main stops on the return direction?",
            "Do you want the closest stop to another place in Iași?",
        ],
        "fare": [
            "Would you like a comparison of single tickets versus a monthly pass for your stay?",
            "Should I explain where to validate tickets on this route?",
            "Do you want student or pensioner discount details?",
        ],
        "schedule": [
            "Would you like the official timetable link for this line?",
            "Should I check how service changes after 23:00 for your trip?",
            "Do you want typical travel time to your destination at this hour?",
        ],
        "transfer": [
            "Would you like the simplest transfer point for your destination?",
            "Should I map a backup route with one fewer change?",
            "Do you want walking time between the two stops?",
        ],
        "airport": [
            "Would you like connections from the airport to the city center hotels?",
            "Should I list night options if your flight lands late?",
            "Do you want where to buy tickets right at the airport stop?",
        ],
        "accessibility": [
            "Would you like low-floor vehicles on an alternative line?",
            "Should I find a route with elevators at the main interchange?",
            "Do you want the nearest accessible stop to your destination?",
        ],
        "live": [
            "Would you like live positions for another line you might use?",
            "Should I explain how often buses usually come at this time of day?",
            "Do you want to compare two lines that serve the same area right now?",
        ],
        "default": [
            "Where in Iași are you headed next so I can suggest the best line?",
            "Would you like tram or bus options for the same destination?",
            "Should I help with tickets, transfers, or a night route?",
        ],
    },
    "exhibitions": {
        "current": [
            "Would you like another current exhibition that fits your interests?",
            "Should I suggest what to see first if you only have one hour today?",
            "Do you want practical tips for visiting this exhibition (tickets, crowd)?",
        ],
        "past": [
            "Would you like a current exhibition with a similar theme?",
            "Should I list what replaced or followed that past show?",
            "Do you want future dates for events in the same museum wing?",
        ],
        "future": [
            "Would you like to add this to a visit plan around its opening date?",
            "Should I suggest what you can see in the palace until it opens?",
            "Do you want reminders of other upcoming shows in the same period?",
        ],
        "recommend": [
            "Would you like a shorter list if you are visiting this afternoon only?",
            "Should I prioritize exhibitions that match your profile interests?",
            "Do you want family-friendly versus quiet options?",
        ],
        "planning": [
            "Would you like a 90-minute route that combines two exhibitions?",
            "Should I order them by opening hours so you do not miss one?",
            "Do you want breaks or cafés between exhibitions?",
        ],
        "location": [
            "Would you like walking directions from the main entrance to that wing?",
            "Should I mention which floor desk to ask if you get lost?",
            "Do you want what else is nearby in the same museum section?",
        ],
        "tickets": [
            "Would you like these temporary exhibition prices converted to USD or another currency?",
            "Should I explain how this ticket differs from the main museum admission?",
            "Do you want the combined Palace pass if you are visiting several museums today?",
        ],
        "interests": [
            "Would you like more options in the same theme (art, history, or science)?",
            "Should I widen the search to related temporary shows?",
            "Do you want a mix of free and ticketed exhibitions in that theme?",
        ],
        "default": [
            "Would you like current exhibitions, upcoming ones, or both?",
            "Should I filter by how much time you have today?",
            "Do you want recommendations based on your profile interests?",
        ],
    },
}


def _detect_topic(guide: str, user_message: str, assistant_message: str) -> str:
    guide = guide if guide in _TOPIC_KEYWORDS else "palace"
    user_l = (user_message or "").lower()
    assist_l = (assistant_message or "").lower()

    # Strong intent in the user's question (avoid generic route winning over airport, etc.)
    if guide == "transport":
        if any(k in user_l for k in ("airport", "aeroport", "flight")):
            return "airport"
        if any(k in user_l for k in ("ticket", "fare", "pass", "price", "pay")):
            return "fare"
        if any(k in user_l for k in ("transfer", "change", "connection")):
            return "transfer"
    if guide == "palace":
        if any(k in user_l for k in ("wheelchair", "accessible", "elevator")):
            return "accessibility"
        if any(k in user_l for k in ("ticket", "price", "admission", "cost")):
            return "tickets"
    if guide == "exhibitions":
        if any(k in user_l for k in ("ticket", "price", "admission", "cost", "how much")):
            return "tickets"
        if any(k in user_l for k in ("past", "ended", "was on")):
            return "past"
        if any(k in user_l for k in ("upcoming", "future", "next month")):
            return "future"
        if any(k in user_l for k in ("current", "now", "today", "ongoing")):
            return "current"

    best_topic = "default"
    best_score = 0
    for topic, keywords in _TOPIC_KEYWORDS[guide].items():
        score = sum(3 for kw in keywords if kw in user_l)
        score += sum(1 for kw in keywords if kw in assist_l)
        if score > best_score:
            best_score = score
            best_topic = topic
    return best_topic


def _pick_from_pool(pool: list[str], turn_index: int, user_message: str) -> str:
    if not pool:
        return "What would you like to know next?"
    # Rotate by turn and lightly by message length to vary consecutive replies
    seed = (turn_index * 17 + len(user_message or "")) % len(pool)
    return pool[seed]


def pick_contextual_follow_up(
    guide: str,
    user_message: str,
    assistant_message: str,
    turn_index: int = 0,
) -> str:
    guide_key = guide if guide in _FOLLOW_UP_POOLS else "palace"
    topic = _detect_topic(guide_key, user_message, assistant_message)
    pools = _FOLLOW_UP_POOLS[guide_key]
    pool = pools.get(topic) or pools["default"]
    return _pick_from_pool(pool, turn_index, user_message)


def ensure_contextual_follow_up(
    guide: str,
    user_message: str,
    assistant_message: str,
    turn_index: Optional[int] = None,
) -> str:
    """
    Return assistant text with a single contextual follow-up question.
    Strips generic closings; keeps a specific model question if already present.
    """
    text = strip_generic_follow_ups(assistant_message or "")
    sentences = _split_sentences(text)
    last = sentences[-1] if sentences else ""

    if last.endswith("?") and not _is_generic_follow_up(last):
        return text

    follow_up = pick_contextual_follow_up(
        guide,
        user_message,
        text,
        turn_index if turn_index is not None else 0,
    )

    if not text:
        return follow_up

    if not text.endswith((".", "!", "?")):
        text += "."
    return f"{text} {follow_up}"
