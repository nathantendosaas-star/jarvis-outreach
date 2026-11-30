"""Safe, human-reviewable outreach draft helpers.

This module creates contact links only; it never sends a message.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from urllib.parse import quote
from typing import Any


BANNED_PHRASES = (
    "i hope this email finds you well", "i'm reaching out because", "dear sir/madam",
    "greetings of the day", "we offer", "our services include", "game-changer",
    "revolutionize", "skyrocket", "boost your sales", "take your business to the next level",
    "limited spots", "last chance", "urgent", "just checking in", "bumping this",
)


def channel_for(angle: str, phone: str, email: str) -> str:
    requested = str(angle or "").casefold()
    if requested in {"whatsapp", "call"} and phone:
        return requested
    if requested == "email" and email:
        return "email"
    if requested == "dm":
        return "dm"
    if phone:
        return "whatsapp"
    if email:
        return "email"
    return "visit"


def contact_links(phone: str, email: str, message: str) -> tuple[str, str]:
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    wa = f"https://wa.me/{digits}?text={quote(message)}" if digits else ""
    mailto = f"mailto:{email}?body={quote(message)}" if email else ""
    return wa, mailto


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text or "") if part.strip()]


def banned_phrases(text: str) -> list[str]:
    lower = (text or "").casefold()
    return [phrase for phrase in BANNED_PHRASES if phrase in lower]


def variety_offenders(items: list[dict[str, Any]]) -> list[str]:
    offenders: set[str] = set()
    openings: dict[str, str] = {}
    all_sentences: list[tuple[str, str]] = []
    for item in items:
        lead_id = str(item.get("lead_id", ""))
        first = (item.get("m1") or "").strip().splitlines()[0].casefold()
        if first and first in openings:
            offenders.update({lead_id, openings[first]})
        elif first:
            openings[first] = lead_id
        for sentence in _sentences(item.get("m1", "")):
            all_sentences.append((lead_id, sentence.casefold()))
    for index, (left_id, left) in enumerate(all_sentences):
        for right_id, right in all_sentences[index + 1:]:
            if left_id != right_id and SequenceMatcher(None, left, right).ratio() >= 0.9:
                offenders.update({left_id, right_id})
    return sorted(offenders)


def validate_drafts(items: list[dict[str, Any]], inputs: dict[str, str]) -> list[str]:
    """Return lead IDs whose drafts violate deterministic safety checks."""
    offenders: set[str] = set()
    allowed_digits = set(re.findall(r"\d", " ".join(inputs.values())))
    for item in items:
        lead_id = str(item.get("lead_id", ""))
        text = " ".join(str(item.get(key, "")) for key in ("m1", "f1", "f2", "subject"))
        if banned_phrases(text) or any(digit not in allowed_digits for digit in re.findall(r"\d", text)):
            offenders.add(lead_id)
    offenders.update(variety_offenders(items))
    return sorted(offenders)
