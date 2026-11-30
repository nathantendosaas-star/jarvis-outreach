"""CLI entry point. Pipeline stages are added incrementally."""
from __future__ import annotations

import argparse

from .config import Settings
from .sheets import GoogleSheets, SHEETS


def init_sheet() -> None:
    settings = Settings.from_env(require_runtime_secrets=False)
    if not settings.sheet_id or not settings.service_account_json:
        raise SystemExit("SHEET_ID and GOOGLE_SERVICE_ACCOUNT_JSON are required for init-sheet")
    client = GoogleSheets(settings.sheet_id, settings.service_account_json)
    client.ensure_tabs(SHEETS)
    print("Sheet schema initialized.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m engine.run")
    parser.add_argument("stage", choices=["init-sheet"])
    args = parser.parse_args()
    if args.stage == "init-sheet":
        init_sheet()


if __name__ == "__main__":
    main()
