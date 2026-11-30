"""Build compact, source-labelled evidence packs for the pain-point model.

Only fields already collected by code are included.  Review text is accepted as
an in-memory input but is never written by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PainPack:
    lead_id: str
    name: str
    text: str
    evidence_ids: frozenset[str]


def _value(row: dict[str, Any], *keys: str, default: str = "not fetched") -> str:
    for key in keys:
        value = row.get(key)
        if value not in (None, "", [], {}):
            return str(value)
    return default


def _evidence_line(lead: dict[str, Any], evidence: dict[str, Any]) -> str:
    values = {
        "status": _value(evidence, "status_code"),
        "ssl": "ok" if str(evidence.get("ssl_ok", "")).lower() == "true" else "no",
        "resp_ms": _value(evidence, "resp_ms"),
        "ps_mobile": _value(evidence, "ps_mobile"),
        "lcp": _value(evidence, "lcp"),
        "copyright": _value(evidence, "copyright_year"),
        "viewport": _value(evidence, "viewport"),
        "cta": _value(evidence, "cta"),
        "wa": _value(evidence, "wa_link"),
        "booking": _value(evidence, "booking"),
        "social_last_post": _value(evidence, "social_last_post"),
        "website": "yes" if lead.get("website") else "no",
        "fb_only": "yes" if lead.get("facebook") and not lead.get("website") else "no",
    }
    return "E: " + " ".join(f"{key}={value}" for key, value in values.items())


def _places_line(evidence: dict[str, Any]) -> str:
    keys = ("rating", "reviews", "owner_replies", "price_level")
    if not any(evidence.get(key) not in (None, "") for key in keys):
        return "G: not fetched"
    return "G: " + " ".join(f"{key}={_value(evidence, key)}" for key in keys)


def _review_lines(evidence: dict[str, Any]) -> list[str]:
    reviews = evidence.get("reviews_data") or evidence.get("reviews_json") or []
    if isinstance(reviews, str):
        return []  # JSON parsing belongs at the API boundary; never guess here.
    if not isinstance(reviews, list):
        return []
    lines: list[str] = []
    for index, review in enumerate(reviews[:5], 1):
        if not isinstance(review, dict):
            continue
        when = str(review.get("date") or review.get("published_at") or "unknown")[:10]
        stars = str(review.get("rating") or review.get("stars") or "?")
        text = " ".join(str(review.get("text", "")).split())[:280]
        if text:
            lines.append(f'R{index}: [{when}] {stars}* "{text}"')
    return lines


def _comparable_rows(lead_id: str, lead: dict[str, Any], leads: list[dict[str, Any]], evidence_by_id: dict[str, dict[str, Any]]) -> list[str]:
    def score(item: dict[str, Any]) -> tuple[int, float]:
        ev = evidence_by_id.get(str(item.get("lead_id", "")), {})
        fields = ("status_code", "ps_mobile", "lcp", "cta", "booking", "wa_link")
        complete = sum(ev.get(field) not in (None, "") for field in fields)
        try:
            distance = float(item.get("distance_m", "999999"))
        except (TypeError, ValueError):
            distance = 999999.0
        return (-complete, distance)

    candidates = [item for item in leads if str(item.get("lead_id")) != lead_id]
    if len(candidates) < 2:
        return []
    candidates.sort(key=score)
    lines: list[str] = []
    for index, item in enumerate(candidates[:3], 1):
        ev = evidence_by_id.get(str(item.get("lead_id", "")), {})
        fields = {
            "ps_mobile": _value(ev, "ps_mobile"), "lcp": _value(ev, "lcp"),
            "cta": _value(ev, "cta"), "booking": _value(ev, "booking"),
            "wa": _value(ev, "wa_link"),
        }
        for key in ("rating", "reviews"):
            if ev.get(key) not in (None, ""):
                fields[key] = str(ev[key])
        lines.append(f"C{index}: {_value(item, 'name', default='Unnamed')} | " + " ".join(f"{k}={v}" for k, v in fields.items()))
    return lines


def build_pain_packs(leads: list[dict[str, Any]], evidence_by_id: dict[str, dict[str, Any]], *, angles: dict[str, str] | None = None, comparison_pool: list[dict[str, Any]] | None = None) -> list[PainPack]:
    """Build one deterministic pack per approved lead in the current run."""
    angles = angles or {}
    comparison_pool = comparison_pool or leads
    packs: list[PainPack] = []
    for lead in leads:
        lead_id = str(lead.get("lead_id", ""))
        evidence = evidence_by_id.get(lead_id, {})
        lines = [_evidence_line(lead, evidence), _places_line(evidence)]
        lines.extend(_review_lines(evidence))
        competitors = _comparable_rows(lead_id, lead, comparison_pool, evidence_by_id)
        if competitors:
            lines.extend(competitors)
        else:
            lines.append("C: not fetched (fewer than 2 comparable audited leads)")
        lines.append(f"ANGLE: {angles.get(lead_id, 'not provided')}")
        ids = {f"E:{token.split('=', 1)[0]}" for token in lines[0].removeprefix("E: ").split()}
        ids.update({"G:rating", "G:reviews", "G:owner_replies", *(f"R{i}" for i in range(1, len(_review_lines(evidence)) + 1))})
        ids.update({f"C{i}:{field}" for i in range(1, len(competitors) + 1) for field in ("ps_mobile", "lcp", "cta", "booking", "wa", "rating", "reviews")})
        packs.append(PainPack(lead_id, str(lead.get("name", lead_id)), "\n".join(lines), frozenset(ids)))
    return packs


def validate_pain_results(results: list[dict[str, Any]], packs: list[PainPack]) -> list[dict[str, Any]]:
    """Drop unsupported citations, duplicate themes, and overlong output."""
    by_id = {pack.lead_id: pack for pack in packs}
    allowed_themes = {"discovery", "contact", "trust", "speed", "conversion", "reputation", "competitive"}
    cleaned: list[dict[str, Any]] = []
    for item in results:
        lead_id = str(item.get("lead_id", ""))
        pack = by_id.get(lead_id)
        if not pack:
            continue
        points: list[dict[str, Any]] = []
        themes: set[str] = set()
        for point in item.get("pain_points", [])[:2]:
            theme = str(point.get("theme", ""))
            citations = [str(c) for c in point.get("evidence", [])]
            if theme not in allowed_themes or theme in themes or not citations or not all(c in pack.evidence_ids for c in citations):
                continue
            themes.add(theme)
            point["rank"] = len(points) + 1
            points.append(point)
        item = {**item, "lead_id": lead_id, "pain_points": points, "thin_evidence": bool(item.get("thin_evidence")) or len(points) < 2}
        cleaned.append(item)
    return cleaned
