"""
Temporary exhibition ticket pricing (Palace of Culture — four museums).
"""

from __future__ import annotations

import unicodedata

EXCHANGE_RATE_EUR_RON = 5

TEMPORARY_EXHIBITION_TICKET_INFO: dict = {
    "name": "Temporary exhibition ticket",
    "description": (
        "Admission to a temporary exhibition at any of the four museums "
        "inside the Palace of Culture (separate from the permanent museum ticket)."
    ),
    "currency_display": "EUR",
    "payment_note": (
        "Paid in Romanian lei (RON) at the museum or on Muzeu.ro; "
        "euro amounts are indicative (1 EUR ≈ 5 RON)."
    ),
    "purchase_online": "https://muzeu.ro",
    "applies_to_museums": [
        "Art Museum",
        "Museum of Moldavian History",
        "Ethnographic Museum of Moldavia",
        "Ștefan Procopiu Science and Technical Museum",
        "Ștefan Procopiu Science and Technique Museum",
    ],
    "prices_eur": {
        "full_ticket": {"box_office": "€2.80", "online": "€2"},
        "reduced_50_percent": {"box_office": "€1.40", "online": "€1"},
        "reduced_75_percent": {"box_office": "€0.70", "online": "€0.50"},
        "free_ticket": {"box_office": "€0", "online": "€0"},
    },
    "notes": {
        "reduced_tickets": "Reduced tickets apply only to eligible visitor categories.",
        "free_ticket": "Free admission applies only to eligible visitor categories.",
    },
}

# Substrings matched against normalized museum name (lowercase, no diacritics)
_PALACE_MUSEUM_MARKERS = (
    "art museum",
    "museum of moldavian history",
    "ethnographic museum of moldavia",
    "stefan procopiu",
    "science and technical museum",
    "science and technique museum",
)


def _normalize_museum(text: str) -> str:
    text = (text or "").lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.strip()


def is_palace_museum_exhibition(museum: str) -> bool:
    """True if the exhibition is hosted at one of the four Palace museums."""
    m = _normalize_museum(museum)
    if not m:
        return False
    if m in ("palace of culture iasi", "palace of culture"):
        return False
    return any(marker in m for marker in _PALACE_MUSEUM_MARKERS)


def temporary_exhibition_ticket_for_exhibition() -> dict:
    """Fields to attach to an exhibition record at a Palace museum."""
    return {
        "at_palace_museum": True,
        "temporary_exhibition_ticket_eur": dict(
            TEMPORARY_EXHIBITION_TICKET_INFO["prices_eur"]
        ),
    }
