"""Deterministic safety and evidence gates applied after Gemini responds."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


# Keys are code-produced fields only.  OSM fields are deliberately absent.
SIGNAL_KEYS = {
    "ps_mobile", "lcp", "copyright_year", "viewport", "cta", "wa_link", "branches",
    "rating", "reviews", "last_review", "keyword_flags", "usd_pathway", "clientele",
    "active_hiring", "ad_spend", "location_tier", "social_activity", "registered_company",
}
USD_PATHWAY_KEYS = {"usd_pathway", "keyword_flags", "clientele"}
OSM_KEYS = {"osm", "osm_phone", "osm_website", "osm_tags", "osm_age"}


@dataclass(frozen=True)
class GateSummary:
    results: list[dict[str, Any]]
    rejected_for_budget: int
    invalid_signals: int


def _signal_key(signal: Any) -> str | None:
    if isinstance(signal, str):
        return signal
    if isinstance(signal, dict):
        value = signal.get("key")
        return str(value) if value is not None else None
    return None


def apply_research_gates(results: list[dict[str, Any]], evidence: dict[str, dict[str, Any]], *, currency: str) -> GateSummary:
    """Remove invented signal keys and downgrade unsupported Qualified verdicts."""
    cleaned: list[dict[str, Any]] = []
    rejected_for_budget = 0
    invalid_signals = 0
    for raw in results:
        item = dict(raw)
        lead_id = str(item.get("id", ""))
        row = evidence.get(lead_id, {})
        valid: list[dict[str, str]] = []
        for signal in item.get("signals", []) if isinstance(item.get("signals", []), list) else []:
            key = _signal_key(signal)
            if key not in SIGNAL_KEYS or key in OSM_KEYS or key not in row or row.get(key) in (None, "", False, "-"):
                invalid_signals += 1
                continue
            signal_type = signal.get("type", "") if isinstance(signal, dict) else ""
            valid.append({"key": key, "type": str(signal_type)})
        item["signals"] = valid
        verdict = item.get("verdict")
        if verdict not in {"Qualified", "Unverified", "Rejected"}:
            verdict = "Unverified"
        independent = {signal["key"] for signal in valid}
        if verdict == "Qualified" and len(independent) < 3:
            verdict = "Unverified"
            item["reason"] = "Fewer than three independent evidence signals."
        if currency == "USD" and verdict == "Qualified" and not independent.intersection(USD_PATHWAY_KEYS):
            verdict = "Unverified"
            item["reason"] = "No evidence of a USD payment pathway."
        # Code-side hard reject: no reachable channel at all.
        if not any(row.get(key) not in (None, "", False, "-") for key in ("phone", "website", "social")):
            verdict = "Rejected"
            item["reason"] = "No reachable contact channel."
        if verdict == "Rejected" and "budget" in str(item.get("reason", "")).lower():
            rejected_for_budget += 1
        item["verdict"] = verdict
        cleaned.append(item)
    return GateSummary(cleaned, rejected_for_budget, invalid_signals)

