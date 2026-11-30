"""Google Sheets state with batched reads/writes only."""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from typing import Protocol

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build


SHEETS: dict[str, list[str]] = {
    "Runs": ["run_id", "created", "niche", "area", "price", "currency", "leads_wanted", "stage", "status", "tokens_used"],
    "Candidates": ["run_id", "lead_id", "name", "area", "phone", "website", "facebook", "osm_id", "osm_last_edit", "source"],
    "Evidence": ["lead_id", "audited_on", "status_code", "ssl_ok", "resp_ms", "ps_mobile", "lcp", "cls", "copyright_year", "viewport", "cta", "wa_link", "social_last_post", "branches"],
    "Research": ["run_id", "lead_id", "tier", "verdict", "signals", "niche_fit", "reachability"],
    "CRM": ["Name", "Area", "Niche", "Budget Tier", "Price Point Requested", "Confidence", "Evidence Summary", "Phone", "WhatsApp", "Email", "Social", "Decision Maker", "Outreach Angle", "Source", "Source Verified Date", "Source Date", "Reviewer Verdict", "Status"],
    "Holding": ["lead_id", "name", "reason"],
    "Rejected": ["lead_id", "name", "failed_gate", "reason"],
    "Pain": ["run_id", "lead_id", "json", "created"],
    "Review": ["lead_id", "name", "channel", "pain_points", "draft", "follow_up", "wa_link", "mailto_link", "status"],
    "Usage": ["date", "model", "calls", "tokens"],
    "DoNotContact": ["phone", "email", "name"],
}


class SheetStore(Protocol):
    def ensure_tabs(self, schema: dict[str, list[str]]) -> None: ...
    def append_rows(self, tab: str, rows: list[list[object]]) -> None: ...
    def read_rows(self, tab: str) -> list[list[str]]: ...


@dataclass
class InMemorySheets:
    tabs: dict[str, list[list[str]]] = field(default_factory=dict)

    def ensure_tabs(self, schema: dict[str, list[str]]) -> None:
        for tab, headers in schema.items():
            self.tabs.setdefault(tab, [headers.copy()])

    def append_rows(self, tab: str, rows: list[list[object]]) -> None:
        self.tabs[tab].extend([[str(cell) for cell in row] for row in rows])

    def read_rows(self, tab: str) -> list[list[str]]:
        return self.tabs[tab]


class GoogleSheets:
    def __init__(self, spreadsheet_id: str, encoded_service_account_json: str):
        info = json.loads(base64.b64decode(encoded_service_account_json).decode("utf-8"))
        credentials = Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
        self.spreadsheet_id = spreadsheet_id
        self.service = build("sheets", "v4", credentials=credentials, cache_discovery=False)

    def ensure_tabs(self, schema: dict[str, list[str]]) -> None:
        metadata = self.service.spreadsheets().get(spreadsheetId=self.spreadsheet_id).execute()
        existing = {sheet["properties"]["title"] for sheet in metadata.get("sheets", [])}
        additions = [{"addSheet": {"properties": {"title": name}}} for name in schema if name not in existing]
        if additions:
            self.service.spreadsheets().batchUpdate(spreadsheetId=self.spreadsheet_id, body={"requests": additions}).execute()
        header_data = [{"range": f"'{name}'!A1", "values": [headers]} for name, headers in schema.items()]
        self.service.spreadsheets().values().batchUpdate(
            spreadsheetId=self.spreadsheet_id,
            body={"valueInputOption": "RAW", "data": header_data},
        ).execute()

    def append_rows(self, tab: str, rows: list[list[object]]) -> None:
        if not rows:
            return
        self.service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{tab}'!A:Z",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": rows},
        ).execute()

    def read_rows(self, tab: str) -> list[list[str]]:
        result = self.service.spreadsheets().values().get(spreadsheetId=self.spreadsheet_id, range=f"'{tab}'!A:Z").execute()
        return result.get("values", [])
