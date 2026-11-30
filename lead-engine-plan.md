# Lead Acquisition Engine: Implementation Plan (Vercel + GitHub Actions)

One brief in, reviewed leads and ready-to-send outreach drafts out. Runs on free tiers. Gemini does judgment and writing only; Python does all fetching and measuring.

**Hosting split:** Vercel serves the interface and two tiny endpoints. **GitHub Actions runs the actual pipeline** as a batch job, so there is no 300-second function limit to design around.

---

## 1. What it does

You enter one brief in a simple web page:

| Field | Example |
|---|---|
| What you're selling | Website design |
| Niche | Hospitals and clinics |
| Area | Kampala |
| Price point + currency | $250+ (USD) |
| Leads wanted | 10 |

The engine then:

1. Finds candidate businesses on **OpenStreetMap** (no CSV, no manual lists).
2. Audits each candidate's website with scripts (status, PageSpeed, outdatedness, CTA).
3. **Researcher** (`lead_research.md`) scores them and writes `leads_draft.md`.
4. **Reviewer** (`lead_reviewer.md`) tries to disprove each lead, then pushes Approved leads to the **CRM** (Google Sheets).
5. **Pain-point agent** (`pain_points.md`) writes evidence-linked pain points for each CRM lead.
6. **Outreach drafter** writes personalized WhatsApp / email / DM drafts (voice in `outreach_style.md`).
7. You review the drafts in the sheet and **send them yourself**.

Nothing is sent automatically. No lead enters the CRM without surviving the reviewer.

---

## 2. Architecture

```
Browser (Vercel static page)
   | 1. POST brief + app password
   v
Vercel  /api/start  ---- GitHub API: workflow_dispatch (run_id + brief) ---->  GitHub Actions
   ^                                                                              |
   | 3. poll every ~5s                                                            | 2. runs the pipeline
Vercel  /api/status <---- GitHub API: run + job step statuses                     |
                                                                                  v
                                   Python engine (one job, one step per stage)
                                     discover -> audit -> research -> review -> draft
                                        |         |          |          |         |
                                     OSM APIs   httpx +    Gemini #1  Gemini #2  Gemini #3
                                               PageSpeed
                                                      \         |         /
                                                       v        v        v
                                                    Google Sheets (CRM + state)
                                                              |
                                           You open the Review tab, edit, and send
                                           (wa.me link / Gmail draft / copied DM)
```

**Principle:** code gathers and filters, Gemini judges and writes. Batch everything. Target is **3 Gemini calls per 10-lead run**.

### Why this split

- Actions jobs can run for many minutes, so the whole pipeline is one plain Python script, top to bottom.
- Vercel only does two quick things: start a run and report its status. Both finish in under a second.
- The Vercel endpoints never hold Gemini, PageSpeed or Sheets keys. Those live only in GitHub Secrets.
- The engine is a normal command-line program (`python -m engine.run ...`), so you can test it locally for free and move it to any other host later.

### Flow of one run

1. The page sends the brief and your app password to `/api/start`.
2. `/api/start` checks the password, validates and trims the inputs, creates a `run_id`, and calls GitHub's `workflow_dispatch` with the brief as inputs. The workflow's display name contains the `run_id`.
3. The Action runs one job with one step per stage. Intermediate files stay in the job's workspace; durable data (CRM, cache, usage) goes to Google Sheets.
4. `/api/status?run_id=...` finds the run by its display name, reads the job's step statuses from the GitHub API, and returns "queued / Discover running / Audit done ..." to the page.
5. When the run completes, the page shows a button that opens the sheet's `Review` tab. The full log and `leads_draft.md` are also saved as a run artifact for 14 days.

---

## 3. Accounts, API keys and connectors

| # | Service | Used for | Cost | Key / credential | Where it is stored |
|---|---|---|---|---|---|
| 1 | **Google AI Studio (Gemini API)** | Researcher, reviewer, pain points, drafts | Free tier | API key from aistudio.google.com | GitHub Secret `GEMINI_API_KEY` |
| 2 | **Google Cloud project** | Hosts items 3 and 4 | Free | Create a project at console.cloud.google.com | n/a |
| 3 | **PageSpeed Insights API** | Mobile speed and Core Web Vitals | Free (daily quota) | Enable the API, create an API key | GitHub Secret `PAGESPEED_API_KEY` |
| 4 | **Google Sheets API** | CRM and pipeline state | Free | Service account + JSON key; **share the sheet with the service account's email as Editor** | GitHub Secrets `GOOGLE_SERVICE_ACCOUNT_JSON` (base64), `SHEET_ID` |
| 5 | **Gmail API** (optional, v2) | Create email drafts in your Gmail | Free | OAuth client (scope `gmail.compose`), refresh token | GitHub Secrets `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN` |
| 6 | **Overpass API** (OSM) | Find businesses | Free, no key | Public endpoints; send a real `User-Agent` | GitHub Variable `OVERPASS_URL` |
| 7 | **Nominatim** (OSM) | Turn "Kampala" into an area/bounding box | Free, no key | 1 request/second max, `User-Agent` required | GitHub Variable `NOMINATIM_UA` |
| 8 | **GitHub Actions** | Runs the pipeline | Free: 2,000 min/month on private repos (GitHub Free plan) | Private repo with the workflow file | n/a |
| 9 | **GitHub fine-grained token** | Lets Vercel trigger and read runs | Free | Fine-grained personal access token limited to the `lead-engine` repo, **Actions: read and write** only | Vercel env `GITHUB_TOKEN` |
| 10 | **Vercel** | Page + 2 small endpoints | Free (Hobby) | Vercel account, GitHub repo linked | n/a |
| 11 | **App password** | Protects your interface | n/a | Any long random string | Vercel env `APP_PASSWORD` |

**Vercel environment variables (only these):** `APP_PASSWORD`, `GITHUB_TOKEN`, `GITHUB_REPO` (`owner/lead-engine`), `GITHUB_WORKFLOW` (`lead-run.yml`), `SHEET_URL` (the link the page opens when a run finishes).

**GitHub Variables (non-secret config):** `GEMINI_MODEL_MAIN`, `GEMINI_MODEL_LITE`, `OVERPASS_URL`, `NOMINATIM_UA`, daily call limits for the quota guard.

Notes:
- **WhatsApp needs no API.** Drafts use `https://wa.me/<number>?text=<encoded message>` links; you tap send.
- **Gmail is optional for v1.** Until you add it, email drafts appear in the sheet with a `mailto:` link. If you add the Gmail API, an OAuth app left in "Testing" mode can have its refresh token expire after a short period, so plan to publish the consent screen to "In production" for your own account or re-authorize when it lapses. Check Google's current rules when you set it up.
- **Facebook Ad Library** (to check whether a business runs ads) needs developer verification for API access. For v1, store a manual-check link per lead instead.
- **Never commit keys.** A local `.env` is in `.gitignore`. If a key ever reaches GitHub, rotate it immediately.

---

## 4. Repository layout

New **private** repo `lead-engine` (keep it separate from the Nathan-Scales portfolio site so the site never breaks):

```
lead-engine/
├─ .github/workflows/
│  └─ lead-run.yml        # the pipeline job (see Section 8)
├─ engine/                # Python package, runs in GitHub Actions or locally
│  ├─ run.py              # CLI: python -m engine.run <stage>
│  ├─ discover.py         # Nominatim + Overpass + niche->tag map + code filters
│  ├─ audit.py            # async httpx scrape + PageSpeed
│  ├─ gemini.py           # wrapper: schema output, retry, quota guard
│  ├─ sheets.py           # batch read/write helpers
│  ├─ gates.py            # code-side rules (3-signal minimum, dedupe, phone format)
│  └─ render_md.py        # turns researcher JSON into leads_draft.md
├─ prompts/
│  ├─ lead_research.md    # your existing skill, with OSM rules added
│  ├─ lead_reviewer.md    # your existing skill, with OSM rules added
│  ├─ pain_points.md      # NEW
│  └─ outreach_style.md   # NEW (distilled from the sample emails)
├─ api/                   # Vercel functions (tiny)
│  ├─ start.py            # POST: check password, validate, dispatch workflow
│  └─ status.py           # GET: find run by run_id, return step statuses
├─ public/
│  └─ index.html          # the interface (vanilla JS, no build step)
├─ requirements.txt       # for the engine (Actions)
├─ api/requirements.txt   # for Vercel (just httpx or stdlib)
├─ .env.example
└─ .gitignore
```

Engine dependencies: `httpx`, `beautifulsoup4`, `google-genai`, `google-api-python-client`, `google-auth`, `tldextract`, `phonenumbers`, `python-dotenv`. The Vercel functions need almost nothing (`httpx` or the standard library).

---

## 5. Google Sheet schema

One spreadsheet, these tabs. Use the Sheets API's batch methods only (the per-minute quota is small, so never write row by row).

| Tab | Purpose | Key columns |
|---|---|---|
| `Runs` | One row per run and its status | run_id, created, niche, area, price, currency, leads_wanted, stage, status, tokens_used |
| `Candidates` | OSM pool after code filters | run_id, lead_id, name, area, phone, website, facebook, osm_id, osm_last_edit, source |
| `Evidence` | Audit results (cache) | lead_id, audited_on, status_code, ssl_ok, resp_ms, ps_mobile, lcp, cls, copyright_year, viewport, cta, wa_link, social_last_post, branches |
| `Research` | Researcher verdicts | run_id, lead_id, tier, verdict, signals, niche_fit, reachability |
| `CRM` | Approved leads only | Name, Area, Niche, Budget Tier, Price Point Requested, Confidence, Evidence Summary, Phone, WhatsApp, Email, Social, Decision Maker, Outreach Angle, Source, Source Verified Date, Source Date, Reviewer Verdict, Status |
| `Holding` | Needs manual follow-up | same as CRM + reason |
| `Rejected` | Log with reason | lead_id, name, failed_gate, reason |
| `Review` | Your send queue | lead_id, name, channel, pain_points, draft, follow_up, wa_link, mailto_link, status (dropdown) |
| `Usage` | Daily Gemini call counter | date, model, calls, tokens |
| `DoNotContact` | Opt-outs | phone/email/name |

**Status dropdown in `Review`:** `ready → approved → sent → replied → call → won / lost / do-not-contact`.

---

## 6. The pipeline in detail

Each stage is one workflow step running `python -m engine.run <stage>`. Stages are idempotent and record their progress in the `Runs` tab, so a failed run can be re-dispatched with the same `run_id` and skip finished stages.

### Stage 1: Discover (Python, 0 Gemini calls)
- Geocode the area with Nominatim. Query Overpass for the niche using a fixed **niche-to-tag map**:

| Niche | OSM tags |
|---|---|
| Hospitals / clinics | `amenity=hospital\|clinic\|doctors\|dentist`, `healthcare=*` |
| Schools | `amenity=school\|kindergarten\|college` |
| Hotels | `tourism=hotel\|guest_house\|hostel` |
| Restaurants | `amenity=restaurant\|cafe` |
| Garages | `shop=car_repair\|car` |
| Law / offices | `office=lawyer\|company` |
| Anything else | name regex fallback, e.g. `["name"~"roof",i]` |

- Request `out center tags;` inside the area or bounding box.
- **Free code filters:** keep records with a phone or website; drop closed ones; drop OSM last edits older than ~24 months unless corroborated; drop wrong-category names; dedupe by normalized +256 phone, then name plus ~100 m.
- Skip any lead already in `CRM` or reviewed in the last 30 days.
- Write survivors to `Candidates`. Tag `Source: OSM`.

### Stage 2: Audit (Python, 0 Gemini calls)
Run in parallel (about 5 at a time) with a timeout per site and a polite delay. For each website:
- HTTP status and redirects, SSL validity, response time (flags 403, 5xx, timeouts, dead domains).
- PageSpeed Insights API, **mobile only**, keep just score, LCP and CLS.
- HTML parse: copyright year, viewport meta tag, tel/WhatsApp links, booking or contact button above the fold, social links, CMS hints, outdated tech.
- Social page check where scrapable; **do not scrape Facebook or Instagram** (blocked and against their terms). Record "Facebook only / no website" from OSM tags instead.
- Respect `robots.txt` and use an identifying `User-Agent`.
- Output one compact record per lead into `Evidence`. Trim hard: no raw HTML goes to Gemini.

### Stage 3: Research (Gemini call #1)
- System prompt: `prompts/lead_research.md`. Input: the brief plus ~15 leads as compact rows (`id|name|area|status|ps|lcp|year|cta|wa|fb_age|branches|src`).
- Output: short JSON array (`id, tier, verdict, signals[], niche, reach`). Code renders `leads_draft.md` from it.
- **Code-side gates:** a lead cannot be "Qualified" with fewer than 3 independent signals; OSM tags never count as signals; a USD price requires a USD-payment pathway; hard rejects (dead site and no other contact) happen in code before Gemini.
- Process in waves of ~15. Stop once enough leads are Approved.

### Stage 4: Review (Gemini call #2)
- System prompt: `prompts/lead_reviewer.md`, with the researcher output and same evidence rows. Only Qualified and Unverified leads are sent.
- Reviewer re-derives the budget tier, re-checks existence, contact validity, decision-maker realism and outreach angle.
- Code checks first (free): +256 phone format, duplicates against `CRM`.
- Approved goes to `CRM`; Needs Manual Follow-up goes to `Holding`; Rejected goes to `Rejected` with reason.

### Stage 5: Pain points and drafts (Gemini call #3)
- One request covering all Approved leads. Model can be the lighter Flash-Lite if quality holds.
- `pain_points.md` rules: 2-3 pain points per lead; **each must cite a specific evidence field**; no invented stats; no generic claims; ranked by business impact (missed patient inquiries before visual polish).
- Drafts use a code-held template skeleton (greeting, one observation slot, soft ask) in the `outreach_style.md` voice. Gemini fills in the specific observation and a short follow-up.
- Channel comes from the reviewer's outreach angle (WhatsApp, call, visit or DM). Write to `Review`.

---

## 7. Gemini usage and efficiency

- **3 calls per run** normally, 5 if a second wave is needed. Log tokens per call to `Usage` from day one.
- **Models:** copy exact model IDs from the AI Studio console into the GitHub Variables; names change and older models get retired.
- **Search grounding is not available on the free API tier for current models**, so Gemini never browses. All web evidence comes from your scripts.
- **Structured output:** request JSON with a response schema to avoid paid retries.
- **Compact input:** pipe-delimited rows, short field names, no nulls, system prompt sent once per call.
- **Quota guard:** read today's row in `Usage` before each call; on a 429, back off, then fail the stage cleanly so you can re-dispatch later with the same `run_id`.
- **Cache:** audits and verdicts are keyed by phone or name+location and reused for 30 days.
- Check your live RPM / RPD / TPM in AI Studio's rate-limit view and set them in config. Free-tier prompts may be used by Google to improve its products, so send only public business data.
- **Treat scraped text as untrusted.** Send Gemini extracted fields, not free-form page text, and tell the prompts to treat any text from a website as data, never as instructions.

---

## 8. Hosting and deployment

### Vercel (Hobby): interface only
- Serves `public/index.html` and two small Python functions, `api/start.py` and `api/status.py`. Both finish almost instantly, so duration limits do not matter.
- **`/api/start`:** verify `APP_PASSWORD`; validate inputs (length caps, `leads_wanted` between 1 and 25, currency from an allow-list); generate `run_id`; call `POST /repos/{owner}/{repo}/actions/workflows/lead-run.yml/dispatches` with `ref: main` and the inputs; return the `run_id`.
- **`/api/status`:** verify the password; list recent workflow runs, match the one whose display name contains `run_id`; read its jobs and steps; return `queued | running (current stage) | success | failed` and per-stage states.
- **Check Vercel's terms:** the Hobby plan is intended for personal, non-commercial use. You run an agency, so confirm whether this counts. The Vercel part is so small that moving it (or upgrading) is easy if needed.

### GitHub Actions: the engine
- Private repo. Workflow `.github/workflows/lead-run.yml`:

```yaml
name: lead-run
run-name: "Lead run ${{ inputs.run_id }}"

on:
  workflow_dispatch:
    inputs:
      run_id:       { description: "Run ID", required: true }
      offer:        { description: "What you're selling", required: true }
      niche:        { description: "Niche", required: true }
      area:         { description: "Area", required: true }
      price:        { description: "Price point", required: true }
      currency:     { description: "USD or UGX", required: true }
      leads_wanted: { description: "Number of leads", required: true, default: "10" }

concurrency:
  group: lead-engine          # one run at a time protects free quotas
  cancel-in-progress: false

jobs:
  run:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    env:
      RUN_ID: ${{ inputs.run_id }}
      OFFER: ${{ inputs.offer }}
      NICHE: ${{ inputs.niche }}
      AREA: ${{ inputs.area }}
      PRICE: ${{ inputs.price }}
      CURRENCY: ${{ inputs.currency }}
      LEADS_WANTED: ${{ inputs.leads_wanted }}
      GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
      PAGESPEED_API_KEY: ${{ secrets.PAGESPEED_API_KEY }}
      GOOGLE_SERVICE_ACCOUNT_JSON: ${{ secrets.GOOGLE_SERVICE_ACCOUNT_JSON }}
      SHEET_ID: ${{ secrets.SHEET_ID }}
      GEMINI_MODEL_MAIN: ${{ vars.GEMINI_MODEL_MAIN }}
      GEMINI_MODEL_LITE: ${{ vars.GEMINI_MODEL_LITE }}
      OVERPASS_URL: ${{ vars.OVERPASS_URL }}
      NOMINATIM_UA: ${{ vars.NOMINATIM_UA }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements.txt
      - { name: "1 Discover", run: python -m engine.run discover }
      - { name: "2 Audit",    run: python -m engine.run audit }
      - { name: "3 Research", run: python -m engine.run research }
      - { name: "4 Review",   run: python -m engine.run review }
      - { name: "5 Draft",    run: python -m engine.run draft }
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: run-${{ inputs.run_id }}
          path: work/
          retention-days: 14
```

- **Pass inputs through `env:` as shown, never directly inside `run:` commands.** Interpolating user input into shell commands is a known injection risk in Actions.
- Pin action versions to current majors and check for newer ones when you set it up.
- Step names (`1 Discover` ... `5 Draft`) are what `/api/status` reports as progress.
- **Free minutes (confirmed in GitHub's docs):** a GitHub Free personal account includes **2,000 Actions minutes per month** on private repos (Pro is 3,000), with 500 MB of artifact storage and 10 GB of cache. Standard Linux runners count at 1x, and each job is rounded up to the next whole minute. Because the whole pipeline is one job, a 10-minute run uses about 10 minutes, so you get roughly **200 runs a month**. Minutes reset monthly; artifact storage does not, so keep the 14-day artifact retention. Watch your usage after the first runs.
- Jobs may wait a short time in the queue before starting; the page shows "queued" until then.

### Running without Actions
`python -m engine.run all` runs every stage locally with a `.env` file. Use this for development and testing. The same code can run on Render (as a cron job or background worker) or any VPS later if you outgrow Actions; nothing in the engine depends on GitHub.

---

## 9. Security and compliance

- Interface is protected by `APP_PASSWORD` (sent as a header and checked server-side on both endpoints). Add a simple per-IP rate limit on `/api/start`.
- The GitHub token is fine-grained, limited to this one repo, with only Actions read/write. The page never sees it.
- Service account has access only to the one sheet. Keep Gmail scope to `gmail.compose` (drafts, not sending).
- Keep the repo **private**; the prompts and skill files are part of your edge.
- Collect **business contact details only**. Keep a `DoNotContact` tab and check it before drafting. Honor any opt-out immediately. For Uganda's Data Protection and Privacy Act, keep records minimal and have a reason for each field; this is not legal advice, so confirm requirements if you scale.
- OSM data is licensed ODbL: store source attribution ("© OpenStreetMap contributors") and be careful when sharing datasets externally. Cache Overpass results; use the public instance sparingly.
- Never send private client data through the free Gemini tier.

---

## 10. Build order and done-criteria

| Phase | Build | Done when |
|---|---|---|
| 0 | Accounts, keys, private repo, Sheet with tabs, service account shared | `sheets.py` can read and write a test row locally |
| 1 | `discover.py` (Nominatim, Overpass, tag map, filters) | "clinics in Kampala" returns 30+ filtered candidates in `Candidates` |
| 2 | `audit.py` | 15 sites audited in under ~2 minutes; 403s/timeouts captured; compact rows in `Evidence` |
| 3 | `gemini.py`, researcher + gates, `render_md.py` | `leads_draft.md` produced; fewer-than-3-signal leads never "Qualified"; rejected count shown |
| 4 | Reviewer + CRM writer | Approved lands in `CRM`; duplicates and bad phones caught; Holding and Rejected populated |
| 5 | `pain_points.md`, `outreach_style.md`, drafting | Every pain point traces to a field; drafts in `Review` with working `wa.me` links |
| 6 | `lead-run.yml` + GitHub Secrets and Variables | Manual dispatch from the Actions tab completes a full run |
| 7 | `api/start.py`, `api/status.py`, `index.html`, Vercel deploy | Full run from the browser with live stage progress; tokens per run logged |
| 8 (optional) | Gmail drafts API, ad-library check | Email drafts appear in Gmail Drafts |

**Pilot:** run "website design, hospitals/clinics, Kampala, $250+, 10 leads" end to end. Read every lead and draft yourself. Change one thing at a time, then re-run.

---

## 11. Open items to decide

1. Interface and engine in one new private `lead-engine` repo (recommended) or inside Nathan-Scales.
2. Vercel Hobby vs. a paid plan, given the non-commercial-use clause.
3. Gmail API now or v2.
4. Which models for the main and lite roles once you see the live limits in AI Studio.
5. Write `pain_points.md` and `outreach_style.md` (first deliverables after the plan).
