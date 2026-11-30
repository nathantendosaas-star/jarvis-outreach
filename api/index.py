"""Small Vercel FastAPI interface for starting and monitoring a lead run."""
from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
import hmac
import json
import os
import secrets
import threading
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import FastAPI, Header, HTTPException, Query, Request as FastAPIRequest
from pydantic import BaseModel, Field

from engine.brief import Brief, BriefValidationError


app = FastAPI(title="Jarvis Outreach")
_rate_lock = threading.Lock()
_rate: dict[str, deque[datetime]] = defaultdict(deque)
_active_runs: set[str] = set()


class StartRequest(BaseModel):
    password: str = Field(min_length=1, max_length=256)
    offer: str
    niche: str
    area: str
    price: str
    currency: str
    leads_wanted: int = 10


def _env(name: str, *, required: bool = True) -> str:
    value = os.getenv(name, "").strip()
    if required and not value:
        raise HTTPException(status_code=503, detail=f"Interface is missing {name}")
    return value


def _check_password(candidate: str) -> None:
    expected = _env("APP_PASSWORD")
    if not hmac.compare_digest(candidate, expected):
        raise HTTPException(status_code=401, detail="Invalid password")


def _rate_limit(request: FastAPIRequest) -> None:
    address = request.client.host if request.client else "unknown"
    now = datetime.now(UTC)
    with _rate_lock:
        bucket = _rate[address]
        while bucket and now - bucket[0] > timedelta(minutes=1):
            bucket.popleft()
        if len(bucket) >= 30:
            raise HTTPException(status_code=429, detail="Too many requests; try again shortly")
        bucket.append(now)


def _github(path: str, *, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    token = _env("GITHUB_TOKEN")
    request = Request(
        "https://api.github.com/" + path.lstrip("/"),
        method=method,
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "jarvis-outreach-interface"},
    )
    if payload is not None:
        request.data = json.dumps(payload).encode("utf-8")
        request.add_header("Content-Type", "application/json")
    try:
        with urlopen(request, timeout=15) as response:
            content = response.read()
            return json.loads(content) if content else None
    except HTTPError as exc:
        if exc.code in {401, 403}:
            raise HTTPException(status_code=502, detail="GitHub authorization failed") from exc
        if exc.code == 404:
            raise HTTPException(status_code=502, detail="GitHub workflow or repository was not found") from exc
        raise HTTPException(status_code=502, detail="GitHub request failed") from exc
    except URLError as exc:
        raise HTTPException(status_code=502, detail="GitHub is unavailable") from exc


def _repo() -> str:
    return _env("GITHUB_REPO")


@app.post("/api/start")
def start(body: StartRequest, request: FastAPIRequest) -> dict[str, str]:
    _rate_limit(request)
    _check_password(body.password)
    run_id = f"web-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3)}"
    try:
        brief = Brief.from_mapping({"run_id": run_id, "offer": body.offer, "niche": body.niche, "area": body.area,
                                    "price": body.price, "currency": body.currency, "leads_wanted": body.leads_wanted})
    except BriefValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    with _rate_lock:
        if _active_runs:
            raise HTTPException(status_code=409, detail="A lead run is already being started")
        _active_runs.add(run_id)
    workflow = os.getenv("GITHUB_WORKFLOW", "lead-run.yml")
    try:
        _github(f"repos/{_repo()}/actions/workflows/{workflow}/dispatches", method="POST", payload={"ref": "main", "inputs": {
            "run_id": brief.run_id, "offer": brief.offer, "niche": brief.niche, "area": brief.area,
            "price": str(brief.price), "currency": brief.currency, "leads_wanted": str(brief.leads_wanted)}})
    except Exception:
        with _rate_lock:
            _active_runs.discard(run_id)
        raise
    return {"run_id": run_id, "status": "queued"}


def _stage_state(steps: list[dict[str, Any]]) -> list[dict[str, str]]:
    wanted = ("1 Discover", "2 Audit", "3 Research", "4 Review", "5 Pain", "6 Draft")
    found = {step.get("name"): step for step in steps}
    return [{"name": name, "status": str(found.get(name, {}).get("status", "queued")),
             "conclusion": str(found.get(name, {}).get("conclusion") or "")} for name in wanted]


@app.get("/api/status")
def status(request: FastAPIRequest, run_id: str = Query(..., min_length=1, max_length=100), x_app_password: str | None = Header(default=None, alias="X-App-Password")) -> dict[str, Any]:
    _rate_limit(request)
    _check_password(x_app_password or "")
    runs = _github(f"repos/{_repo()}/actions/workflows/{os.getenv('GITHUB_WORKFLOW', 'lead-run.yml')}/runs?event=workflow_dispatch&per_page=50")
    matching = [run for run in runs.get("workflow_runs", []) if run_id in str(run.get("display_title", "")) or run_id in str(run.get("name", ""))]
    if not matching:
        return {"run_id": run_id, "status": "queued", "current_stage": None, "stages": _stage_state([])}
    run = matching[0]
    jobs = _github(f"repos/{_repo()}/actions/runs/{run['id']}/jobs?per_page=20")
    steps = [step for job in jobs.get("jobs", []) for step in job.get("steps", [])]
    stages = _stage_state(steps)
    current = next((stage["name"] for stage in stages if stage["status"] == "in_progress"), None)
    state = str(run.get("status", "queued"))
    if state == "completed":
        state = "success" if run.get("conclusion") == "success" else "failed"
    with _rate_lock:
        if state in {"success", "failed"}:
            _active_runs.discard(run_id)
    result = {"run_id": run_id, "status": state, "current_stage": current, "stages": stages}
    if state == "success" and os.getenv("SHEET_URL"):
        result["review_url"] = os.getenv("SHEET_URL", "")
    return result
