"""Polite, compact website audits.  This module never sends lead data to logs."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib import robotparser

import httpx
from bs4 import BeautifulSoup


@dataclass(frozen=True)
class Evidence:
    lead_id: str
    audited_on: str
    status_code: str = ""
    ssl_ok: bool = False
    resp_ms: int = 0
    ps_mobile: str = ""
    lcp: str = ""
    cls: str = ""
    copyright_year: str = ""
    viewport: bool = False
    cta: bool = False
    wa_link: bool = False
    social_last_post: str = ""
    branches: str = ""
    domain_resolves: bool = False
    mailto: bool = False
    social_link_present: bool = False
    booking: bool = False
    cms: str = ""
    keyword_flags: tuple[str, ...] = ()
    title: str = ""
    meta_description: str = ""
    hero_text: str = ""
    error: str = ""

    def sheet_row(self) -> list[str]:
        # Keep this order aligned with the durable Evidence tab schema.
        return [self.lead_id, self.audited_on, self.status_code, str(self.ssl_ok).lower(), str(self.resp_ms),
                self.ps_mobile, self.lcp, self.cls, self.copyright_year, str(self.viewport).lower(),
                str(self.cta).lower(), str(self.wa_link).lower(), self.social_last_post, self.branches]


KEYWORDS = {
    "intl": r"\binternational\b|\bintl\b", "usd": r"\busd\b|\$\s?", "insurance": r"insurance",
    "ngo": r"\bngo\b|non[- ]profit", "expat": r"expat", "tourist": r"touris(?:t|m)", "export": r"export",
}
CTA_RE = re.compile(r"book|appointment|contact|call us|enquir|reserve|schedule", re.I)
BOOKING_RE = re.compile(r"book|appointment|reserve|booking", re.I)
SOCIAL_RE = re.compile(r"(?:facebook|instagram|linkedin|twitter|x\.com)\.com", re.I)


def _normal_url(url: str) -> str:
    return url if re.match(r"^https?://", url, re.I) else "https://" + url


def parse_html(html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    years = re.findall(r"(?:19|20)\d{2}", text)
    links = [(a.get("href") or "") for a in soup.find_all("a")]
    lower_links = [link.lower() for link in links]
    meta = soup.find("meta", attrs={"name": re.compile("description", re.I)})
    generator = soup.find("meta", attrs={"name": re.compile("generator", re.I)})
    flags = tuple(key for key, pattern in KEYWORDS.items() if re.search(pattern, text, re.I))
    return {
        "copyright_year": max(years, default=""),
        "viewport": soup.find("meta", attrs={"name": re.compile("viewport", re.I)}) is not None,
        "cta": bool(CTA_RE.search(text[:5000])), "booking": bool(BOOKING_RE.search(text[:5000])),
        "wa_link": any("wa.me" in link or "api.whatsapp.com" in link for link in lower_links),
        "mailto": any(link.startswith("mailto:") for link in lower_links),
        "social_link_present": any(SOCIAL_RE.search(link) for link in lower_links),
        "cms": (generator.get("content", "")[:80] if generator else ""),
        "keyword_flags": flags, "title": (soup.title.get_text(" ", strip=True)[:160] if soup.title else ""),
        "meta_description": (meta.get("content", "")[:300] if meta else ""),
        "hero_text": text[:300],
    }


async def _pagespeed(client: httpx.AsyncClient, url: str, api_key: str | None) -> dict[str, str]:
    if not api_key:
        return {}
    response = await client.get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed",
                                params={"url": url, "strategy": "mobile", "key": api_key}, timeout=45)
    response.raise_for_status()
    payload = response.json()
    lighthouse = payload.get("lighthouseResult", {})
    audits = lighthouse.get("audits", {})
    score = (lighthouse.get("categories", {}).get("performance", {}).get("score"))
    return {"ps_mobile": str(round(score * 100)) if isinstance(score, (int, float)) else "",
            "lcp": str(audits.get("largest-contentful-paint", {}).get("numericValue", "")),
            "cls": str(audits.get("cumulative-layout-shift", {}).get("numericValue", ""))}


async def audit_site(lead_id: str, website: str | None, *, headers: dict[str, str], timeout: float = 20,
                     pagespeed_key: str | None = None, client: httpx.AsyncClient | None = None) -> Evidence:
    audited = datetime.now(UTC).isoformat()
    if not website:
        return Evidence(lead_id, audited, status_code="no_web")
    url = _normal_url(website)
    own_client = client is None
    http = client or httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=timeout)
    try:
        parsed = urlparse(url)
        robots = robotparser.RobotFileParser()
        try:
            robots_response = await http.get(urljoin(url, "/robots.txt"), timeout=min(timeout, 10))
            if robots_response.status_code < 400:
                robots.parse(robots_response.text.splitlines())
                if not robots.can_fetch(headers.get("User-Agent", "*"), url):
                    return Evidence(lead_id, audited, status_code="robots_denied")
        except httpx.HTTPError:
            pass
        started = time.perf_counter()
        response = await http.get(url)
        elapsed = int((time.perf_counter() - started) * 1000)
        parsed_html = parse_html(response.text) if response.status_code < 500 else {}
        speed = {}
        if response.status_code < 400:
            try:
                speed = await _pagespeed(http, str(response.url), pagespeed_key)
            except (httpx.HTTPError, ValueError):
                speed = {}
        return Evidence(lead_id, audited, status_code=str(response.status_code), ssl_ok=parsed.scheme == "https",
                        resp_ms=elapsed, domain_resolves=True, **parsed_html, **speed)
    except (httpx.HTTPError, ValueError) as exc:
        code = "timeout" if isinstance(exc, httpx.TimeoutException) else "unreachable"
        return Evidence(lead_id, audited, status_code=code, ssl_ok=urlparse(url).scheme == "https", error=type(exc).__name__)
    finally:
        if own_client:
            await http.aclose()


async def audit_many(leads: list[dict[str, Any]], *, user_agent: str, concurrency: int = 5,
                     pagespeed_key: str | None = None, timeout: float = 20) -> list[Evidence]:
    semaphore = asyncio.Semaphore(concurrency)
    headers = {"User-Agent": user_agent}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=timeout) as client:
        async def one(lead: dict[str, Any]) -> Evidence:
            async with semaphore:
                return await audit_site(str(lead["lead_id"]), lead.get("website"), headers=headers,
                                        timeout=timeout, pagespeed_key=pagespeed_key, client=client)
        return await asyncio.gather(*(one(lead) for lead in leads))
