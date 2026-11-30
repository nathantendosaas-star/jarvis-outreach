"""CLI entry point. Pipeline stages are added incrementally."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

from pydantic import BaseModel, RootModel, Field

from .brief import Brief
from .config import Settings
from .discover import OSMDiscovery, filter_elements
from .audit import audit_many
from .gates import apply_research_gates
from .gemini import call
from .render_md import write_leads_draft
from .review import route_reviews
from .pain_evidence import build_pain_packs, validate_pain_results
from .drafts import channel_for, contact_links, validate_drafts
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


async def audit(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    settings = Settings.from_env(require_runtime_secrets=False)
    if args.dry_run:
        fixture = Path(args.fixture or Path(__file__).parents[1] / "tests/fixtures/overpass_clinics.json")
        candidates = filter_elements(json.loads(fixture.read_text(encoding="utf-8"))["elements"])
        # Dry runs deliberately avoid network access; no-website records still exercise the stage contract.
        evidence = [await audit_many([{"lead_id": item.lead_id, "website": None}], user_agent="dry-run@example.test") for item in candidates[:settings.wave_size]]
        print(json.dumps({"stage": "Audit", "status": "dry-run", "audited": len(evidence)}))
        return
    if not settings.sheet_id or not settings.service_account_json:
        raise SystemExit("SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON are required for a live audit run")
    client = GoogleSheets(settings.sheet_id, settings.service_account_json)
    rows = client.read_rows("Candidates")
    if not rows:
        raise SystemExit("Candidates tab is empty; run discover first")
    headers, data = rows[0], rows[1:]
    index = {name: headers.index(name) for name in headers}
    leads = [{key: row[pos] if pos < len(row) else "" for key, pos in index.items()} for row in data if row and row[index.get("run_id", 0)] == brief.run_id]
    evidence = await audit_many(leads, user_agent=f"jarvis-outreach/0.1 ({settings.bot_contact})",
                                concurrency=settings.audit_concurrency, pagespeed_key=settings.pagespeed_api_key)
    client.append_rows("Evidence", [item.sheet_row() for item in evidence])
    print(json.dumps({"stage": "Audit", "status": "complete", "audited": len(evidence)}))


class ResearchSignal(BaseModel):
    key: str
    type: str = ""


class ResearchItem(BaseModel):
    id: str
    tier: str
    verdict: str
    signals: list[ResearchSignal] = Field(default_factory=list)
    niche_fit: int = 0
    reach: int = 0
    reason: str = ""


class ResearchResponse(RootModel[list[ResearchItem]]):
    pass


class ReviewerItem(BaseModel):
    id: str
    verdict: str
    failed_gate: str | None = None
    tier: str = ""
    decision_maker: str = ""
    outreach_angle: str = "whatsapp"
    evidence_summary: list[str] = Field(default_factory=list)
    reason: str = ""


class ReviewerResponse(RootModel[list[ReviewerItem]]):
    pass


class PainPoint(BaseModel):
    rank: int = 0
    theme: str
    claim: str
    evidence: list[str] = Field(default_factory=list)
    why_it_costs: str = ""
    competitor_gap: str | None = None
    verify_in_30s: str = ""
    offer_link: str = ""
    confidence: str = "medium"


class PainItem(BaseModel):
    lead_id: str
    snapshot: str = ""
    pain_points: list[PainPoint] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)
    thin_evidence: bool = False
    notes: str = ""


class PainResponse(RootModel[list[PainItem]]):
    pass


class DraftItem(BaseModel):
    lead_id: str
    channel: str
    register: str = "formal"
    m1: str
    f1: str = ""
    f2: str = ""
    subject: str | None = None
    verify_before_send: str = ""
    send_notes: str = ""


class DraftResponse(RootModel[list[DraftItem]]):
    pass


def _compact_research_rows(candidates: list[dict[str, str]], evidence: list[dict[str, str]]) -> tuple[str, dict[str, dict[str, str]]]:
    evidence_by_id = {row.get("lead_id", ""): row for row in evidence}
    candidates_by_id = {row.get("lead_id", ""): row for row in candidates}
    merged: dict[str, dict[str, str]] = {}
    fields = ("id", "name", "area", "status", "ps", "lcp", "year", "cta", "wa", "wa_possible",
              "fb_age", "branches", "rating", "reviews", "last_review", "kw", "src", "osm_age")
    rows = []
    for lead_id, candidate in candidates_by_id.items():
        audit_row = evidence_by_id.get(lead_id, {})
        merged_row = {**candidate, **audit_row}
        merged[lead_id] = merged_row
        values = {
            "id": lead_id, "name": candidate.get("name", "-"), "area": candidate.get("area", "-"),
            "status": audit_row.get("status_code", "no_web"), "ps": audit_row.get("ps_mobile", "-"),
            "lcp": audit_row.get("lcp", "-"), "year": audit_row.get("copyright_year", "-"),
            "cta": audit_row.get("cta", "-"), "wa": audit_row.get("wa_link", "-"),
            "wa_possible": candidate.get("wa_possible", "-"), "fb_age": audit_row.get("social_last_post", "-"),
            "branches": audit_row.get("branches", "-"), "rating": audit_row.get("rating", "-"),
            "reviews": audit_row.get("reviews", "-"), "last_review": audit_row.get("last_review", "-"),
            "kw": audit_row.get("keyword_flags", "-"), "src": candidate.get("source", "OSM"),
            "osm_age": candidate.get("osm_last_edit", "-"),
        }
        rows.append("|".join(str(values[field] or "-") for field in fields))
    return "id|name|area|status|ps|lcp|year|cta|wa|wa_possible|fb_age|branches|rating|reviews|last_review|kw|src|osm_age\n" + "\n".join(rows), merged


async def research(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    if args.dry_run:
        print(json.dumps({"stage": "Research", "status": "dry-run", "qualified": 0, "unverified": 0, "rejected": 0}))
        return
    settings = Settings.from_env(require_runtime_secrets=True)
    client = GoogleSheets(settings.sheet_id or "", settings.service_account_json or "")
    candidate_rows, evidence_rows = client.read_rows("Candidates"), client.read_rows("Evidence")
    if len(candidate_rows) < 2:
        raise SystemExit("Candidates tab is empty; run discover first")
    def records(rows: list[list[str]]) -> list[dict[str, str]]:
        return [dict(zip(rows[0], row)) for row in rows[1:] if row]
    candidates = [row for row in records(candidate_rows) if row.get("run_id") == brief.run_id]
    evidence = records(evidence_rows) if len(evidence_rows) > 1 else []
    payload_rows, evidence_by_id = _compact_research_rows(candidates, evidence)
    prompt = Path(__file__).parents[1] / "prompts/lead_research.md"
    response = call(prompt.read_text(encoding="utf-8"), brief.prompt_data() + "\n<FIELD_ROWS>\n" + payload_rows + "\n</FIELD_ROWS>", ResearchResponse, model=settings.gemini_model_main, api_key=settings.gemini_api_key)
    raw_results = [item.model_dump() for item in response.root]
    gated = apply_research_gates(raw_results, evidence_by_id, currency=brief.currency)
    client.append_rows("Research", [[brief.run_id, item.get("id", ""), item.get("tier", ""), item.get("verdict", ""), json.dumps(item.get("signals", []), separators=(",", ":")), str(item.get("niche_fit", "")), str(item.get("reach", ""))] for item in gated.results])
    output = Path("work/leads_draft.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    write_leads_draft(output, gated.results, evidence_by_id, rejected_for_budget=gated.rejected_for_budget)
    counts = {status: sum(item.get("verdict") == status for item in gated.results) for status in ("Qualified", "Unverified", "Rejected")}
    print(json.dumps({"stage": "Research", "status": "complete", **counts, "invalid_signals": gated.invalid_signals, "rejected_for_budget": gated.rejected_for_budget}))


async def review(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    if args.dry_run:
        print(json.dumps({"stage": "Review", "status": "dry-run", "approved": 0, "holding": 0, "rejected": 0}))
        return
    settings = Settings.from_env(require_runtime_secrets=True)
    client = GoogleSheets(settings.sheet_id or "", settings.service_account_json or "")
    def records(rows: list[list[str]]) -> list[dict[str, str]]:
        return [dict(zip(rows[0], row)) for row in rows[1:] if row]
    candidate_rows, evidence_rows, research_rows, crm_rows = (client.read_rows(name) for name in ("Candidates", "Evidence", "Research", "CRM"))
    candidates = {row["lead_id"]: row for row in records(candidate_rows)[0:] if row.get("run_id") == brief.run_id}
    evidence = {row["lead_id"]: row for row in records(evidence_rows) if row.get("lead_id")}
    research = [row for row in records(research_rows) if row.get("run_id") == brief.run_id and row.get("verdict") in {"Qualified", "Unverified"}]
    leads = {lead_id: {**candidates.get(lead_id, {}), **evidence.get(lead_id, {}), **research_row} for lead_id, research_row in ((row["lead_id"], row) for row in research)}
    if not leads:
        raise SystemExit("No Qualified or Unverified research rows found")
    verification_lines = []
    for lead_id, row in leads.items():
        phone, phone_type, wa_possible = __import__("engine.discover", fromlist=["normalize_phone"]).normalize_phone(row.get("phone", ""))
        verification_lines.append("|".join([lead_id, str(row.get("status_code", "") in {"200", "301", "302"}).lower(), str(bool(row.get("website"))).lower(), str(bool(phone)).lower(), phone_type or "-", str(wa_possible and row.get("wa_link") == "true").lower(), str(bool(row.get("social_link_present") or row.get("social"))).lower(), row.get("osm_last_edit", "-"), "false", "1"]))
    prompt = Path(__file__).parents[1] / "prompts/lead_reviewer.md"
    payload = brief.prompt_data() + "\n<VERIFICATION_PACK>\nid|site_live_now|domain_resolves|phone_valid_ug|phone_type|wa_possible|social_link_present|osm_age_months|dupe_match|source_count\n" + "\n".join(verification_lines) + "\n</VERIFICATION_PACK>\n<LEADS>\n" + json.dumps(list(leads.values()), separators=(",", ":")) + "\n</LEADS>"
    response = call(prompt.read_text(encoding="utf-8"), payload, ReviewerResponse, model=settings.gemini_model_main, api_key=settings.gemini_api_key)
    existing = records(crm_rows) if len(crm_rows) > 1 else []
    routed = route_reviews([item.model_dump() for item in response.root], leads, existing, niche=brief.niche, price=str(brief.price), currency=brief.currency)
    client.append_rows("CRM", routed.crm)
    client.append_rows("Holding", routed.holding)
    client.append_rows("Rejected", routed.rejected)
    counts = {"approved": len(routed.crm), "holding": len(routed.holding), "rejected": len(routed.rejected)}
    print(json.dumps({"stage": "Review", "status": "complete", **counts}))


async def pain(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    if args.dry_run:
        print(json.dumps({"stage": "Pain", "status": "dry-run", "packs": 0, "manual_review": 0}))
        return
    settings = Settings.from_env(require_runtime_secrets=True)
    client = GoogleSheets(settings.sheet_id or "", settings.service_account_json or "")

    def records(rows: list[list[str]]) -> list[dict[str, str]]:
        return [dict(zip(rows[0], row)) for row in rows[1:] if row]

    candidate_rows, evidence_rows, crm_rows = (client.read_rows(name) for name in ("Candidates", "Evidence", "CRM"))
    candidates = [row for row in records(candidate_rows) if row.get("run_id") == brief.run_id]
    evidence = {row.get("lead_id", ""): row for row in records(evidence_rows) if row.get("lead_id")}
    crm = records(crm_rows)
    approved: list[dict[str, str]] = []
    for candidate in candidates:
        candidate_name = candidate.get("name", "").casefold()
        candidate_phone = candidate.get("phone", "")
        match = next((row for row in crm if row.get("Name", "").casefold() == candidate_name or (candidate_phone and candidate_phone in row.get("Phone", ""))), None)
        if match and match.get("Reviewer Verdict", "") == "Approved":
            approved.append({**candidate, **evidence.get(candidate.get("lead_id", ""), {}), "outreach_angle": match.get("Outreach Angle", "")})
    if not approved:
        raise SystemExit("No approved CRM leads found for this run")
    angles = {row["lead_id"]: row.get("outreach_angle", "") for row in approved}
    audited_pool = [{**candidate, **evidence.get(candidate.get("lead_id", ""), {})} for candidate in candidates]
    packs = build_pain_packs(approved, evidence, angles=angles, comparison_pool=audited_pool)
    prompt = Path(__file__).parents[1] / "prompts/pain_points.md"
    payload = brief.prompt_data() + "\n<PAIN_PACKS>\n" + "\n\n".join(f"LEAD {pack.lead_id} | {pack.name}\n{pack.text}" for pack in packs) + "\n</PAIN_PACKS>"
    response = call(prompt.read_text(encoding="utf-8"), payload, PainResponse, model=settings.gemini_model_main, api_key=settings.gemini_api_key)
    results = validate_pain_results([item.model_dump() for item in response.root], packs)
    result_by_id = {item["lead_id"]: item for item in results}
    created = __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat()
    client.append_rows("Pain", [[brief.run_id, item["lead_id"], json.dumps(item, separators=(",", ":")), created] for item in results])
    manual_rows = []
    for lead in approved:
        item = result_by_id.get(lead["lead_id"], {"thin_evidence": True, "pain_points": []})
        if item.get("thin_evidence"):
            manual_rows.append([lead["lead_id"], lead.get("name", ""), "", "", "", "", "", "", "manual review"])
    client.append_rows("Review", manual_rows)
    print(json.dumps({"stage": "Pain", "status": "complete", "packs": len(packs), "manual_review": len(manual_rows), "stored": len(results)}))


async def draft(args: argparse.Namespace) -> None:
    brief = _brief_from_args(args.brief)
    if args.dry_run:
        print(json.dumps({"stage": "Draft", "status": "dry-run", "drafts": 0, "skipped": 0}))
        return
    settings = Settings.from_env(require_runtime_secrets=True)
    client = GoogleSheets(settings.sheet_id or "", settings.service_account_json or "")

    def records(rows: list[list[str]]) -> list[dict[str, str]]:
        return [dict(zip(rows[0], row)) for row in rows[1:] if row]

    candidate_rows, pain_rows, crm_rows, dnc_rows = (client.read_rows(name) for name in ("Candidates", "Pain", "CRM", "DoNotContact"))
    candidates = {row.get("lead_id", ""): row for row in records(candidate_rows) if row.get("run_id") == brief.run_id}
    pains = {row.get("lead_id", ""): row for row in records(pain_rows) if row.get("run_id") == brief.run_id}
    crm = records(crm_rows)
    dnc = records(dnc_rows)
    blocked = {str(row.get("phone", "")) for row in dnc} | {str(row.get("email", "")) for row in dnc} | {str(row.get("name", "")).casefold() for row in dnc}
    inputs: dict[str, str] = {}
    payload_rows: list[str] = []
    eligible: list[dict[str, str]] = []
    for lead_id, pain_row in pains.items():
        try:
            pain_json = json.loads(pain_row.get("json", "{}"))
        except json.JSONDecodeError:
            continue
        if pain_json.get("thin_evidence"):
            continue
        candidate = candidates.get(lead_id, {})
        name = candidate.get("name", lead_id)
        match = next((row for row in crm if row.get("Name", "").casefold() == name.casefold()), None)
        if not match or match.get("Reviewer Verdict") != "Approved":
            continue
        phone, email = match.get("Phone", ""), match.get("Email", "")
        if phone in blocked or email in blocked or name.casefold() in blocked:
            continue
        channel = channel_for(match.get("Outreach Angle", ""), phone, email)
        recipient = match.get("Decision Maker", "Owner/Proprietor") or "unknown"
        register = "formal" if any(word in recipient.casefold() for word in ("doctor", "director", "head", "lawyer", "manager")) else "casual"
        source = match.get("Source", "OSM")
        row = {"lead_id": lead_id, "name": name, "area": candidate.get("area", brief.area), "recipient": recipient,
               "register": register, "channel": channel, "source": source, "phone": phone, "email": email,
               "pain": json.dumps(pain_json, separators=(",", ":"))}
        eligible.append(row)
        inputs[lead_id] = json.dumps(row, separators=(",", ":"))
        payload_rows.append("LEAD {lead_id} | {name} | {area} | recipient={recipient} | register={register}\nCHANNEL: primary={channel} | fallback=none\nSOURCE: {source}\nPAIN: {pain}".format(**row))
    if not eligible:
        raise SystemExit("No eligible non-thin approved leads found for drafting")
    sender = "SENDER: name={name} | business={business} | city={city} | what_i_do={what_i_do}".format(
        name=os.getenv("SENDER_NAME", ""), business=os.getenv("SENDER_BUSINESS", ""),
        city=os.getenv("SENDER_CITY", "Kampala"), what_i_do=os.getenv("SENDER_WHAT_I_DO", brief.offer))
    hook = os.getenv("OUTREACH_HOOK", "a short written list of what I found, with a few quick fixes")
    system_prompt = Path(__file__).parents[1] / "prompts/outreach_style.md"
    payload = sender + "\nBRIEF: " + brief.prompt_data() + "\nHOOK: " + hook + "\n<DRAFT_INPUTS>\n" + "\n\n".join(payload_rows) + "\n</DRAFT_INPUTS>"
    response = call(system_prompt.read_text(encoding="utf-8"), payload, DraftResponse, model=settings.gemini_model_main, api_key=settings.gemini_api_key, temperature=0.7)
    drafts = [item.model_dump() for item in response.root]
    offenders = validate_drafts(drafts, {**inputs, "sender": sender, "brief": brief.prompt_data()})
    if offenders:
        retry_payload = payload + "\n<REVISION>Rewrite only these lead IDs to fix banned phrases, unsupported numbers, or repeated openings: " + ",".join(offenders) + ". Return the complete batch JSON.</REVISION>"
        retry = call(system_prompt.read_text(encoding="utf-8"), retry_payload, DraftResponse, model=settings.gemini_model_main, api_key=settings.gemini_api_key, temperature=0.7)
        revised = [item.model_dump() for item in retry.root]
        if not validate_drafts(revised, {**inputs, "sender": sender, "brief": brief.prompt_data()}):
            drafts = revised
    by_id = {item["lead_id"]: item for item in drafts}
    review_rows: list[list[str]] = []
    for row in eligible:
        item = by_id.get(row["lead_id"])
        if not item or validate_drafts([item], {**inputs, "sender": sender, "brief": brief.prompt_data()}):
            continue
        wa, mailto = contact_links(row.get("phone", ""), row.get("email", ""), item.get("m1", ""))
        review_rows.append([row["lead_id"], row["name"], item.get("channel", row["channel"]), row["pain"], item.get("m1", ""), json.dumps({"f1": item.get("f1", ""), "f2": item.get("f2", "")}, separators=(",", ":")), wa, mailto, "ready"])
    client.append_rows("Review", review_rows)
    print(json.dumps({"stage": "Draft", "status": "complete", "drafts": len(review_rows), "skipped": len(eligible) - len(review_rows)}))


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m engine.run")
    parser.add_argument("stage", choices=["init-sheet", "discover", "audit", "research", "pain", "draft"])
    parser.add_argument("--brief", help="Path to a local brief JSON file")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--fixture", help="Overpass JSON fixture for dry runs")
    args = parser.parse_args()
    if args.stage == "init-sheet":
        init_sheet()
    if args.stage == "discover":
        asyncio.run(discover(args))
    if args.stage == "audit":
        asyncio.run(audit(args))
    if args.stage == "research":
        asyncio.run(research(args))
    if args.stage == "review":
        asyncio.run(review(args))
    if args.stage == "pain":
        asyncio.run(pain(args))
    if args.stage == "draft":
        asyncio.run(draft(args))


if __name__ == "__main__":
    main()
