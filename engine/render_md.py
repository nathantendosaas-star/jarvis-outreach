"""Render compact researcher JSON into a human-scannable draft."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any


def render_leads(results: list[dict[str, Any]], evidence: dict[str, dict[str, Any]], *, rejected_for_budget: int = 0) -> str:
    lines = ["# Lead research draft", "", f"Generated: {datetime.utcnow().isoformat()}Z", "",
             f"Rejected for budget: {rejected_for_budget}", ""]
    for item in results:
        row = evidence.get(str(item.get("id", "")), {})
        lines.extend([
            f"## {item.get('id', '')} — {row.get('name', 'Unknown')}",
            f"- Verdict: {item.get('verdict', 'Unverified')}",
            f"- Tier: {item.get('tier', 'unknown')}",
            f"- Niche fit: {item.get('niche_fit', '-')}; Reachability: {item.get('reach', item.get('reachability', '-'))}",
            f"- Reason: {item.get('reason', 'Not provided')}",
            f"- Signals: {', '.join(signal.get('key', '') for signal in item.get('signals', []) if isinstance(signal, dict)) or 'none'}",
            f"- Source: {row.get('source', 'OSM')}",
            f"- OSM last edited: {row.get('osm_last_edit', 'unknown')}", "",
        ])
    return "\n".join(lines)


def write_leads_draft(path: Path, results: list[dict[str, Any]], evidence: dict[str, dict[str, Any]], *, rejected_for_budget: int = 0) -> None:
    path.write_text(render_leads(results, evidence, rejected_for_budget=rejected_for_budget), encoding="utf-8")

