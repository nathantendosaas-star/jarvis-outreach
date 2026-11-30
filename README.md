# Jarvis Outreach

Human-reviewed lead acquisition for Kampala businesses. It discovers and audits public business information, drafts evidence-based outreach, and **never sends a message automatically**.

## Status

Phases 0–8 provide configuration validation, Sheets schema initialization, log redaction, adapted no-tools Gemini prompts, OSM discovery, website auditing, structured Gemini research, deterministic evidence gates, adversarial review, CRM routing, evidence-backed pain-point packs, human-reviewable outreach drafts, a guarded GitHub Actions pipeline, and a password-protected Vercel interface. The engine never sends messages.

## Before any workflow run

1. Make the GitHub repository private. Workflow logs and artifacts must never be exposed publicly.
2. Create a Google Cloud project and enable Google Sheets API and PageSpeed Insights API. Enable Places only if you explicitly choose billing-backed enrichment.
3. Create a service account, share one spreadsheet with its service-account email as an Editor, then store its base64-encoded JSON in GitHub Secret `GOOGLE_SERVICE_ACCOUNT_JSON`. Store the spreadsheet ID as Secret `SHEET_ID`.
4. Create a Gemini API key in Google AI Studio; store it as GitHub Secret `GEMINI_API_KEY`. Configure model IDs in GitHub Variables `GEMINI_MODEL_MAIN` and `GEMINI_MODEL_LITE`.
5. Copy `.env.example` to `.env` for local work. Do not commit `.env` or paste its values into chat.

## Local setup

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pre-commit install
pytest
python -m engine.run init-sheet
```

`init-sheet` creates or updates the expected tabs and headers in one spreadsheet. It requires `SHEET_ID` and a base64-encoded `GOOGLE_SERVICE_ACCOUNT_JSON`; it never logs either value.

## Configuration ownership

| Variable | Location | Secret |
| --- | --- | --- |
| `GEMINI_API_KEY`, `PAGESPEED_API_KEY`, `GOOGLE_SERVICE_ACCOUNT_JSON`, `SHEET_ID` | GitHub Secrets / local `.env` | Yes |
| `GEMINI_MODEL_MAIN`, `GEMINI_MODEL_LITE`, Overpass URL and limits | GitHub Variables / local `.env` | No |
| `APP_PASSWORD`, `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_WORKFLOW`, `SHEET_URL` | Vercel environment | Yes except repo/workflow/sheet URL |
| `BOT_CONTACT` | GitHub Variable / local `.env` | No |

## Verified implementation references

- [Google Sheets batch updates](https://developers.google.com/workspace/sheets/api/guides/batch)
- [Google Sheets values.batchUpdate](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/batchUpdate)
- [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started)
- [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/)
- [Overpass API query documentation](https://dev.overpass-api.de/overpass-doc/en/)
- [Vercel FastAPI](https://vercel.com/docs/frameworks/backend/fastapi)
- [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)

Later phases add the remaining verified references before their clients are implemented.

## Phase 3 research

After auditing, run the researcher stage for the same brief:

```sh
python -m engine.run research --brief brief.json
```

The stage sends only compact, code-produced evidence rows to Gemini, validates the structured response, drops invented signal keys, enforces the three-independent-signal rule (plus a USD pathway when applicable), writes accepted verdicts to the `Research` tab, and renders `work/leads_draft.md`. Gemini is never given raw HTML or page text.

## Phase 4 review

Run the reviewer after research:

```sh
python -m engine.run review --brief brief.json
```

The reviewer receives a code-generated verification pack. Code checks Uganda phone validity, existence signals, verified WhatsApp presence, and duplicates before routing approved records to `CRM`; uncertain records go to `Holding`, and rejected records are logged in `Rejected`.

## Phase 5 pain evidence

Run the pain stage after review:

```sh
python -m engine.run pain --brief brief.json
```

The stage builds compact `E:`/`G:`/`R:`/`C:` evidence packs from audited fields, ranks same-run comparables, and sends one structured batch to Gemini with `prompts/pain_points.md`. Citations are checked against the pack; unsupported or duplicate-theme points are dropped. Raw review text is used only in memory and is never stored in Sheets. Leads with thin evidence are written to `Review` as `manual review`; validated JSON is stored in the `Pain` tab for the drafting stage.

## Phase 6 drafts

Run drafting after pain review:

```sh
python -m engine.run draft --brief brief.json
```

The drafter sends one batched, structured request using `prompts/outreach_style.md`, then enforces banned-phrase, repeated-opening, unsupported-number, and DoNotContact checks in code. It creates `wa.me` and `mailto` links but never sends anything. Valid drafts are written to `Review` with status `ready`; a person verifies the observation and edits before sending.

## Phase 7 GitHub Actions run

The `Lead acquisition run` workflow is started from the Actions tab with a unique `run_id`, offer, niche, area, price, currency, and lead count. It checks that the repository is private before checking out code, runs `1 Discover` through `6 Draft` under a single 30-minute concurrency lock, and uploads only stage timings for 14 days. Configure the secrets and repository variables listed in `.env.example`; workflow inputs are passed through environment variables and are not embedded in shell commands.

## Phase 8 web interface

Deploy the project to Vercel with `api/index.py` as the FastAPI entrypoint and `public/index.html` as the static interface. Set only these Vercel environment variables: `APP_PASSWORD`, `GITHUB_TOKEN`, `GITHUB_REPO`, `GITHUB_WORKFLOW` (normally `lead-run.yml`), and `SHEET_URL`. The browser keeps the password in memory for the session, starts the workflow through `/api/start`, polls `/api/status` every five seconds, and receives a Review-sheet link after success. Engine keys stay in GitHub Actions and are never sent to Vercel.

## Phase 2 audit

After discovery, audit the candidates for a run with:

```sh
python -m engine.run audit --brief brief.json
```

The audit honors `robots.txt`, captures failures such as timeouts and HTTP 403/5xx responses, extracts compact HTML signals, and only calls PageSpeed when `PAGESPEED_API_KEY` is configured. It does not scrape social networks and never writes raw page content to Sheets or logs. Offline tests cover the parser and HTTP behavior; this environment does not include Python, so tests must be run in CI or a local Python 3.12 environment.
