"""CLI entry point. Pipeline stages are added incrementally."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .brief import Brief
from .config import Settings
from .discover import OSMDiscovery, filter_elements
from .sheets import GoogleSheets, SHEETS


def init_sheet() -> None:
    settings = Settings.from_env(require_runtime_secrets=False)
    if not settings.sheet_id or not settings.service_account_json:
        raise SystemExit("SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON are required for init-sheet")
    client = GoogleSheets(settings.sheet_id, settings.service_account_json)
    client.ensure_tabs(SHEETS)
    print("Sheet schema initialized.")


def _brief_from_args(path: str | None) -> Brief:
    if path:
        values = json.loads(Path(path).read_text(encoding="utf-8"))
    else:
        import os
        values = {key.lower(): os.getenv(key) for key in ("RUN_ID", "OFFER", "NICHE", "AREA", "PRICE", "CURRENCY", "LEADS_WANTED")}
    return Brief.from_mapping(values)


async def discover(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    if args.dry_run:
        fixture = Path(args.fixture or Path(__file__).parents[1] / "tests/fixtures/overpass_clinics.json")
        candidates = filter_elements(json.loads(fixture.read_text(encoding="utf-8"))["elements"])
        print(json.dumps({"stage": "Discover", "status": "dry-run", "candidates": len(candidates)}))
        return
    settings = Settings.from_env(require_runtime_secrets=False)
    if not settings.sheet_id or not settings.service_account_json:
        raise SystemExit("SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON are required for a live discovery run")
    client = GoogleSheets(settings.sheet_id, settings.service_account_json)
    existing_candidates = client.read_rows("Candidates")
    if any(row and row[0] == brief.run_id for row in existing_candidates[1:]):
        print(json.dumps({"stage": "Discover", "status": "skipped", "reason": "already-complete"}))
        return
    crm = client.read_rows("CRM")
    headers = crm[0] if crm else []
    phone_index = headers.index("Phone") if "Phone" in headers else -1
    name_index = headers.index("Name") if "Name" in headers else -1
    crm_phones = {row[phone_index] for row in crm[1:] if phone_index >= 0 and len(row) > phone_index and row[phone_index]}
    crm_names = {row[name_index] for row in crm[1:] if name_index >= 0 and len(row) > name_index and row[name_index]}
    service = OSMDiscovery(
        user_agent=settings.bot_contact,
        overpass_urls=[settings.overpass_url, *settings.overpass_alternate_urls],
        nominatim_url=settings.nominatim_url,
    )
    candidates, niche = await service.discover(brief.area, brief.niche, crm_phones=crm_phones, crm_names=crm_names)
    client.append_rows("Candidates", [candidate.sheet_row(brief.run_id) for candidate in candidates])
    print(json.dumps({"stage": "Discover", "status": "complete", "candidates": len(candidates), "low_tag_confidence": niche.low_tag_confidence}))


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m engine.run")
    parser.add_argument("stage", choices=["init-sheet", "discover"])
    parser.add_argument("--brief", help="Path to a local brief JSON file")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--fixture", help="Overpass JSON fixture for dry runs")
    args = parser.parse_args()
    if args.stage == "init-sheet":
        init_sheet()
    if args.stage == "discover":
        asyncio.run(discover(args))


if __name__ == "__main__":
    main()
