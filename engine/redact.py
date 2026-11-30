"""Redact lead data before any application log call."""
from __future__ import annotations

import re

EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?256|0)\s?(?:7\d|[1-4]\d)\d{6,8}(?!\w)")
URL_RE = re.compile(r"https?://[^\s]+", re.I)


def redact(value: object) -> str:
    text = str(value)
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    return URL_RE.sub("[REDACTED_URL]", text)


def safe_event(stage: str, **metrics: int | float | str) -> dict[str, int | float | str]:
    """Return structured, non-lead logging fields only."""
    allowed = {"count", "duration_ms", "tokens", "status", "run_id", "stage", "error_code"}
    event: dict[str, int | float | str] = {"stage": stage}
    event.update({key: value for key, value in metrics.items() if key in allowed})
    return event
