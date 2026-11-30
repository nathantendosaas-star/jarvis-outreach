"""Reviewer-stage verification, deterministic gates, and CRM row routing."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from typing import Any

from .discover import normalize_phone


@dataclass(frozen=True)
class ReviewRouting:
    crm: list[list[str]]
    holding: list[list[str]]
    rejected: list[list[str]]
    verdicts: list[dict[str, Any]]


def _duplicate(name: str, phone: str, crm: list[dict[str, str]]) -> bool:
    normalized_name = name.casefold().strip()
    for row in crm:
        existing_name = row.get("Name", row.get("name", "")).casefold().strip()
        existing_phone, _, _ = normalize_phone(row.get("Phone", row.get("phone", "")))
        if phone and existing_phone and phone == existing_phone:
            return True
        if normalized_name and existing_name and SequenceMatcher(None, normalized_name, existing_name).ratio() >= 0.9:
            return True
    return False


def route_reviews(reviews: list[dict[str, Any]], leads: dict[str, dict[str, str]], crm_rows: list[dict[str, str]], *, niche: str, price: str, currency: str, reviewed_on: str | None = None) -> ReviewRouting:
    reviewed_on = reviewed_on or datetime.now(UTC).date().isoformat()
    crm: list[list[str]] = []
    holding: list[list[str]] = []
    rejected: list[list[str]] = []
    verdicts: list[dict[str, Any]] = []
    for review in reviews:
        lead_id = str(review.get("id", ""))
        lead = leads.get(lead_id, {})
        name = lead.get("name", lead_id)
        phone, phone_type, wa_possible = normalize_phone(lead.get("phone", ""))
        site_live = str(lead.get("status_code", "")).isdigit() and 200 <= int(lead["status_code"]) < 400
        domain_resolves = str(lead.get("domain_resolves", "")).lower() == "true" or site_live
        social_present = str(lead.get("social_link_present", "")).lower() == "true" or bool(lead.get("social"))
        existence_count = sum(bool(value) for value in (site_live, domain_resolves, bool(phone), social_present))
        duplicate = _duplicate(name, phone or "", crm_rows)
        model_verdict = review.get("verdict")
        failed_gate = review.get("failed_gate") or None
        reason = str(review.get("reason", ""))
        if duplicate:
            model_verdict, failed_gate, reason = "Rejected", "Duplicate", "Matches an existing CRM record."
        elif not phone and not lead.get("website") and not lead.get("social"):
            model_verdict, failed_gate, reason = "Rejected", "Contact", "No verified contact channel."
        elif existence_count < 2:
            model_verdict, failed_gate, reason = "Needs Manual Follow-up", "Existence", "Fewer than two independent existence signals."
        elif model_verdict not in {"Approved", "Needs Manual Follow-up", "Rejected"}:
            model_verdict, failed_gate, reason = "Needs Manual Follow-up", "Existence", "Reviewer returned an invalid verdict."
        item = {**review, "id": lead_id, "verdict": model_verdict, "failed_gate": failed_gate, "reason": reason}
        verdicts.append(item)
        if model_verdict == "Approved":
            angle = str(review.get("outreach_angle", "whatsapp"))
            crm.append([name, lead.get("area", ""), niche, str(review.get("tier", lead.get("tier", ""))),
                        f"{price} {currency}", "Qualified", "; ".join(review.get("evidence_summary", [])[:3]),
                        phone or "", phone if wa_possible and str(lead.get("wa_link", "")).lower() == "true" else "",
                        lead.get("email", ""), lead.get("social", ""), str(review.get("decision_maker", "Owner/Proprietor")),
                        angle, lead.get("source", "OSM"), reviewed_on, lead.get("osm_last_edit", ""), "Approved", "ready"])
        elif model_verdict == "Needs Manual Follow-up":
            holding.append([lead_id, name, reason])
        else:
            rejected.append([lead_id, name, str(failed_gate or "Unknown"), reason])
    return ReviewRouting(crm, holding, rejected, verdicts)

